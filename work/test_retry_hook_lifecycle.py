from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from retry_hook_lifecycle import enable_retry_retirement

def kernel_exception():
 def watch_retry(uc,address,size,record):
  record['calls']+=1
  if record.get('raise_error'):raise RuntimeError('fixture observation failed')
  if address==0x10002 and record.get('complete',True):record['native_retry']['completed']=True
 return watch_retry

def run(enabled):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'));u.mem_write(0x10080,b'KEEP');normal=[]
 def untouched(uc,address,size,data):normal.append(address)
 existing=u.hook_add(UC_HOOK_CODE,untouched)
 interrupt=u.hook_add(UC_HOOK_INTR,lambda uc,n,data:None)
 if enabled:
  metrics=enable_retry_retirement(u);assert enable_retry_retirement(u) is metrics
 completed=dict(fault_pc='0x10000',access={},native_retry=dict(completed=False),calls=0)
 pending=dict(fault_pc='0x10000',access={},native_retry=dict(completed=False),calls=0,complete=False)
 complete_handle=u.hook_add(UC_HOOK_CODE,kernel_exception(),completed,begin=0x10000,end=0x10004)
 pending_handle=u.hook_add(UC_HOOK_CODE,kernel_exception(),pending,begin=0x10000,end=0x10004)
 u.emu_start(0x10001,0x10800,count=200)
 assert u.reg_read(UC_ARM_REG_R0)==100 and len(normal)==200 and bytes(u.mem_read(0x10080,4))==b'KEEP'
 assert existing in u._callbacks and interrupt in u._callbacks and pending_handle in u._callbacks
 if enabled:
  assert complete_handle not in u._callbacks and completed['calls']==2 and pending['calls']==200
  assert completed['native_retry']['observer_retired'] and metrics==dict(installed=2,retired=1,active=1)
 else:assert completed['calls']==200
 return dict(retirement_enabled=enabled,completed_observer_invocations=completed['calls'],pending_observer_invocations=pending['calls'],native_r0=u.reg_read(UC_ARM_REG_R0),unchanged_global_callbacks=len(normal),memory_sentinel_preserved=True)
cases=[run(False),run(True)]
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'));enable_retry_retirement(u)
record=dict(fault_pc='0x10000',access={},native_retry=dict(completed=False),calls=0,raise_error=True)
h=u.hook_add(UC_HOOK_CODE,kernel_exception(),record,begin=0x10000,end=0x10004)
try:u.emu_start(0x10001,0x10800,count=10)
except RuntimeError as e:assert str(e)=='fixture observation failed'
else:raise AssertionError('Observation failure was swallowed')
assert h in u._callbacks and not record['native_retry'].get('observer_retired')
Path('outputs/verification/retry-observer-lifecycle-controls.json').write_text(json.dumps(dict(passed=True,native_cases=cases,other_code_and_interrupt_hooks_retained=True,pending_observer_retained=True,observation_failure_preserved=True,scope='Host diagnostic callback lifecycle only; guest memory/registers/instruction flow unchanged'),indent=2));print('Native observer calls drop 200 to 2; CPU/RAM and unrelated/pending hooks unchanged')
