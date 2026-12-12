"""Retire exact owned diagnostic-only observers for non-retry alignment faults."""
import json,gc,inspect,hashlib
from pathlib import Path
from legacy_retry_cleanup import cells,SDK_SHA,expected_code
from native_block_observer import same_code
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'work/live-alignment-observer-retirement.json'
def find_code(code,names):
 from types import CodeType
 for name in names:
  matches=[c for c in code.co_consts if isinstance(c,CodeType) and c.co_name==name]
  if len(matches)!=1:raise ValueError('Ambiguous diagnostic observer source')
  code=matches[0]
 return code
def apply_plan(g,path=None):
 path=Path(path) if path is not None else PLAN
 if not path.exists():return
 p=json.loads(path.read_text())
 history=g['out'].get('live_continuation',{}).get('history',[])
 resumed=next((r for r in reversed(history) if r.get('operation')=='resume'),{})
 if resumed.get('report_name')!=p['expected_resume_report'] or g.get('kernel_debug_events') or g['out']['stop_reason']!='Bounded kernel instruction probe completed':raise ValueError('Alignment retirement is not at reviewed clean batch boundary')
 import unicorn
 sdk=Path(unicorn.__file__).parent/'unicorn_py3/unicorn.py'
 if unicorn.__version__!='2.1.4' or hashlib.sha256(sdk.read_bytes()).hexdigest()!=SDK_SHA:raise ValueError('Unsupported SDK metadata')
 code=compile((ROOT/'work/retry_hook_lifecycle.py').read_text(),'verified retry lifecycle','exec')
 expected=find_code(code,['enable_retry_retirement','hook_add','observe']);original=expected_code();u=g['u'];events={id(e):e for e in g['translation_abort_events']};eligible=[];preserved=0
 for handle,pointer in tuple(u._callbacks.items()):
  for thunk in getattr(pointer,'_objects',{}).values():
   if type(thunk).__name__!='CThunkObject':continue
   for wrapper in gc.get_referents(thunk):
    if not inspect.isfunction(wrapper):continue
    wrapped=getattr(wrapper,'__wrapped__',None)
    if not inspect.isfunction(wrapped) or cells(wrapper).get('uc') is not u:continue
    inner=cells(wrapped);observe=inner.get('callback');event=inner.get('user_data')
    if not inspect.isfunction(observe) or observe.__qualname__!='enable_retry_retirement.<locals>.hook_add.<locals>.observe' or id(event) not in events:continue
    closed=cells(observe);callback=closed.get('callback')
    if not inspect.isfunction(callback) or callback.__globals__ is not g or callback.__qualname__!='kernel_exception.<locals>.watch_retry':continue
    if not same_code(observe.__code__,expected) or not same_code(callback.__code__,original) or closed.get('handle')!=[handle] or closed.get('metrics') is not getattr(u,'_owned_retry_retirement',None):raise ValueError('Owned retry observer provenance changed')
    alignment=event.get('fault_kind')=='alignment' and event.get('status')==1 and event.get('access',{}).get('exclusive') and 'no original-instruction retry required' in event.get('expected_resume','')
    if alignment:eligible.append((handle,event,closed['metrics']))
    else:preserved+=1
 if len({h for h,e,m in eligible})!=len(eligible):raise ValueError('Duplicate diagnostic ownership')
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SP
 before=([u.reg_read(r) for r in [UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SP]],g['instruction_clock'].now())
 rows=[]
 for handle,event,metrics in eligible:
  u.hook_del(handle);metrics['active']-=1;metrics['retired']+=1
  event['native_retry']['observer_retired']=True
  event['native_retry']['retirement_reason']='Architectural alignment dispatch has no original-instruction retry to observe; diagnostic only'
  rows.append(dict(handle=handle,fault_pc=event['fault_pc']))
 assert before==([u.reg_read(r) for r in [UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SP]],g['instruction_clock'].now())
 g['out']['alignment_observer_retirement']=dict(checkpoint=g['kernel_instruction_estimate'],reviewed_resume_report=p['expected_resume_report'],retired=rows,pending_other_observers_preserved=preserved,scope='Only exact owned non-retry alignment diagnostics; no CPU/RAM/PTE/clock/IRQ changes or fault completion claims')
 path.rename(path.with_suffix('.applied.json'))
