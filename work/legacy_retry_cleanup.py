"""Retire proven owned diagnostic observers using public hook_del, not guest patches.

The pinned Python SDK metadata is inspected read-only to recover handles that
the original probe did not save. Unknown layouts/code fail closed.
"""
import ast,copy,gc,hashlib,inspect,json
from pathlib import Path
import unicorn
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'work/live-retry-cleanup-plan.json'
SDK_SHA='b4de7d560790a587157b17edd71c83b4f2d2bade2447d1a5433c497468ac8aeb'
FIELDS=['co_code','co_consts','co_names','co_varnames','co_freevars','co_cellvars']

def expected_code():
 tree=ast.parse((ROOT/'work/probe_efi_entry.py').read_text())
 nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='watch_retry']
 if len(nodes)!=1:raise ValueError('Ambiguous owned retry observer')
 node=copy.deepcopy(nodes[0])
 if node.decorator_list or node.args.defaults or node.returns or any(a.annotation for a in node.args.args):raise ValueError('Unexpected observer definition expressions')
 namespace={};module=ast.fix_missing_locations(ast.Module(body=[ast.Import(names=[ast.alias(name='json')]),node],type_ignores=[]))
 exec(compile(module,'owned retry observer','exec'),namespace)
 return namespace['watch_retry'].__code__

def cells(fn):return {name:cell.cell_contents for name,cell in zip(fn.__code__.co_freevars,fn.__closure__ or ())}

def candidates(g):
 sdk=Path(unicorn.__file__).parent/'unicorn_py3/unicorn.py'
 if unicorn.__version__!='2.1.4' or hashlib.sha256(sdk.read_bytes()).hexdigest()!=SDK_SHA:raise ValueError('Unsupported SDK callback metadata layout')
 u=g['u'];expected=expected_code();events={id(e):(i,e) for i,e in enumerate(g['translation_abort_events'])};found=[];pending=0
 for handle,pointer in tuple(u._callbacks.items()):
  objects=getattr(pointer,'_objects',{})
  for thunk in objects.values():
   if type(thunk).__name__!='CThunkObject':continue
   for wrapper in gc.get_referents(thunk):
    if not inspect.isfunction(wrapper):continue
    wrapped=getattr(wrapper,'__wrapped__',None)
    if not inspect.isfunction(wrapped) or wrapped.__qualname__!='Uc.hook_add.<locals>.__hook_code.<locals>.__hook_code_cb':continue
    outer=cells(wrapper)
    if outer.get('uc') is not u or outer.get('func') is not wrapped:continue
    inner=cells(wrapped);callback=inner.get('callback');data=inner.get('user_data')
    if not inspect.isfunction(callback) or callback.__qualname__!='kernel_exception.<locals>.watch_retry':continue
    if callback.__globals__ is not g or id(data) not in events:continue
    if callback.__closure__ or any(getattr(callback.__code__,f)!=getattr(expected,f) for f in FIELDS):raise ValueError('Owned observer source mismatch; no cleanup applied')
    index,event=events[id(data)];retry=event.get('native_retry',{})
    alignment=(event.get('fault_kind')=='alignment' and event.get('status')==1 and event.get('access',{}).get('exclusive') and 'no original-instruction retry required' in event.get('expected_resume',''))
    reason='completed native retry' if retry.get('completed') is True else ('alignment exception requires dispatch, not instruction retry' if alignment else None)
    if reason:found.append((handle,event,dict(event_index=index,fault_pc=event['fault_pc'],reason=reason)))
    else:pending+=1
 if len({h for h,e,r in found})!=len(found):raise ValueError('Ambiguous hook ownership')
 return found,pending

def apply_plan(g,plan=None):
 if plan is None:
  if not PLAN.exists():return None
  plan=json.loads(PLAN.read_text())
 if g['out'].get('legacy_retry_cleanup',{}).get('plan_id')==plan['plan_id']:return None
 if g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('Retry cleanup plan mismatch')
 found,pending=candidates(g);u=g['u'];before=len(u._callbacks)
 if plan.get('mode')=='audit':
  g['out']['legacy_retry_audit']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],eligible=[r for h,e,r in found],pending_owned_observers_preserved=pending,total_hooks=before,sdk_sha256=SDK_SHA,scope='Read-only owned callback inventory; no hooks or CPU state changed')
  return g['out']['legacy_retry_audit']
 record=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],sdk_sha256=SDK_SHA,retired=[],pending_owned_observers_preserved=pending,scope='Owned diagnostic hooks only; no guest registers/RAM/PTEs, device/IRQ hooks or instruction accounting changed')
 g['out']['legacy_retry_cleanup']=record
 for handle,event,detail in found:
  u.hook_del(handle);event['native_retry']['legacy_observer_retired']=True;record['retired'].append(detail)
 record.update(hooks_before=before,hooks_after=len(u._callbacks),complete=True)
 return record
