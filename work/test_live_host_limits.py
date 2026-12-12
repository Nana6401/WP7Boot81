import sys,copy,json,importlib,hashlib
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from live_host_limits import apply_plan
import live_kernel_runtime as runtime
held_resume=runtime.resume_kernel;held_reload=runtime.reload_stateless_adapters
importlib.reload(runtime)
assert held_resume is runtime.resume_kernel and held_reload is runtime.reload_stateless_adapters
plan=dict(plan_id='fixture-512-1024',expected_old_limit=512,new_limit=1024,checkpoint_instructions=610442610)
def context():return dict(options=SimpleNamespace(max_native_faults=512),kernel_instruction_estimate=610442610,out=dict(stop_reason='Bounded translation-abort delivery limit reached',faults=[]),kernel_debug_events=[],translation_abort_events=[dict(fault_kind='translation',native_retry=dict(completed=True)) for _ in range(512)])
g=context();record=apply_plan(g,plan);assert record and g['options'].max_native_faults==1024 and apply_plan(g,plan) is None
checks=[]
for kind in ['ceiling','boolean','checkpoint','old_limit','bugcheck','host_fault','pending_retry','alignment','wrong_stop','count']:
 g=context();p=copy.deepcopy(plan)
 if kind=='ceiling':p['new_limit']=4097
 elif kind=='boolean':p['new_limit']=True
 elif kind=='checkpoint':p['checkpoint_instructions']-=1
 elif kind=='old_limit':p['expected_old_limit']=256
 elif kind=='bugcheck':g['kernel_debug_events'].append({})
 elif kind=='host_fault':g['out']['faults'].append({})
 elif kind=='pending_retry':g['translation_abort_events'][-1]['native_retry']['completed']=False
 elif kind=='alignment':g['translation_abort_events'][-1]['fault_kind']='alignment'
 elif kind=='wrong_stop':g['out']['stop_reason']='Kernel probe: error'
 elif kind=='count':g['translation_abort_events'].pop()
 before=copy.deepcopy(g)
 try:apply_plan(g,p)
 except ValueError:pass
 else:raise AssertionError(kind)
 assert g==before;checks.append(kind)
g=context();g['out']['faults']=[dict(address='0x12402f80',resolution='fixture reviewed earlier model stop')]
p=copy.deepcopy(plan);p['reviewed_host_fault_history_sha256']=hashlib.sha256(json.dumps(g['out']['faults'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
record=apply_plan(g,p);assert record['reviewed_historical_host_faults']==1
g=context();g['out']['faults']=[dict(address='0x1240301c')];before=copy.deepcopy(g)
try:apply_plan(g,p)
except ValueError:pass
else:raise AssertionError('Changed historical fault list bypassed review')
assert g==before
Path('outputs/verification/live-host-limit-controls-20261119.json').write_text(json.dumps(dict(passed=True,stable_imported_function_identities=True,invalid_plans_rejected_without_mutation=checks,hard_ceiling=4096,idempotent=True,exact_reviewed_fault_history_required=True,changed_history_rejected_without_mutation=True),indent=2));print('Bounded checkpoint-only host plans and exact history review validated; invalid plans rejected')
