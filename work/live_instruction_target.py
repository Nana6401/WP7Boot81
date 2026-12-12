"""Cooperative stop before the next translation block after a requested estimate.

Accounting remains the existing TB estimate; the last block can cross the target.
No instruction count, guest result, CPU register or clock is fabricated.
"""
import ast,copy,json
from pathlib import Path
from compact_block_trace import function_code,ROOT
PLAN=ROOT/'work/live-instruction-target.json'

def target_code():
 tree=ast.parse((ROOT/'work/probe_efi_entry.py').read_text())
 node=copy.deepcopy(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='kernel_block'))
 node.body[1].value.args[0].keywords=node.body[1].value.args[0].keywords[:1]
 guard=ast.parse("if kernel_instruction_estimate >= kernel_instruction_target:\n stop_reason_override='Requested estimated instruction target reached';uc.emu_stop();return").body[0]
 node.body.insert(1,guard)
 module=ast.fix_missing_locations(ast.Module(body=[ast.Import(names=[ast.alias(name='time')]),node],type_ignores=[]));ns={}
 exec(compile(module,'owned target-bounded block observer','exec'),ns)
 return ns['kernel_block'].__code__

def apply_plan(g,plan=None):
 if plan is None:
  if not PLAN.exists():return
  plan=json.loads(PLAN.read_text())
 current=g['kernel_instruction_estimate'];target=plan['target']
 if plan['expected_estimate']!=current or type(target) is not int or not current<target<=2_000_000_000 or g.get('kernel_debug_events'):raise ValueError('Instruction target plan/checkpoint invalid')
 held=g['kernel_block'];original=function_code(True)
 if held.__globals__ is not g or held.__closure__:raise ValueError('Not the retained block observer')
 for name in ['co_code','co_consts','co_names','co_varnames','co_freevars','co_cellvars']:
  if getattr(held.__code__,name)!=getattr(original,name):raise ValueError('Block observer differs from audited compact source')
 replacement=target_code()
 g['kernel_instruction_target']=target;held.__code__=replacement
 g['out']['instruction_target']=dict(target=target,installed_at=current,scope='Stop before next TB once existing estimate reaches target; final TB may cross target; no accounting adjustment')
 if PLAN.exists():PLAN.rename(PLAN.with_suffix('.applied.json'))

