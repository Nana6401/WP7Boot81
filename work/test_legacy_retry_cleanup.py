import sys,copy,json,time
from pathlib import Path
from types import FunctionType
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from legacy_retry_cleanup import expected_code,apply_plan

def run(clean):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('01300860fce7'));u.mem_write(0x10200,b'KEEP');u.reg_write(UC_ARM_REG_R1,0x10100)
 events=[];g=dict(u=u,translation_abort_events=events,kernel_instruction_estimate=42,kernel_debug_events=[],out={})
 code=expected_code();owned=[]
 for index in range(24):
  e=dict(fault_pc='0x10080',access=dict(instruction_size=2,execute=False,exclusive=index>=20),native_retry=dict(attempts=0,completed=index<20))
  if index>=20:e.update(fault_kind='alignment',status=1,expected_resume='guest exception dispatch; no original-instruction retry required')
  events.append(e);cb=FunctionType(code,g,'watch_retry');cb.__qualname__='kernel_exception.<locals>.watch_retry';owned.append(u.hook_add(UC_HOOK_CODE,cb,e))
 # Pending observer is owned but not eligible. Another CPU namespace and copied
 # record are deliberately not ours. All must survive cleanup.
 pending=dict(fault_pc='0x10080',access=dict(instruction_size=2),native_retry=dict(attempts=0,completed=False));events.append(pending)
 cb=FunctionType(code,g,'watch_retry');cb.__qualname__='kernel_exception.<locals>.watch_retry';keep=[u.hook_add(UC_HOOK_CODE,cb,pending)]
 foreign=FunctionType(code,dict(g),'watch_retry');foreign.__qualname__=cb.__qualname__;keep.append(u.hook_add(UC_HOOK_CODE,foreign,events[0]));keep.append(u.hook_add(UC_HOOK_CODE,cb,copy.deepcopy(events[0])))
 calls=dict(code=0,write=0,intr=0)
 def observer(*a):calls['code']+=1
 def memory(*a):calls['write']+=1
 def intr(*a):calls['intr']+=1
 keep.extend([u.hook_add(UC_HOOK_CODE,observer),u.hook_add(UC_HOOK_MEM_WRITE,memory),u.hook_add(UC_HOOK_INTR,intr)])
 before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x10000,4096)),list(u.mem_regions()))
 if clean:
  record=apply_plan(g,dict(plan_id='fixture',checkpoint_instructions=42));assert len(record['retired'])==24 and record['pending_owned_observers_preserved']==1
  assert all(h not in u._callbacks for h in owned) and all(h in u._callbacks for h in keep)
  assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x10000,4096)),list(u.mem_regions()))
 start=time.perf_counter();u.emu_start(0x10001,0x10800,count=30000);elapsed=time.perf_counter()-start
 u.mem_write(0x10010,bytes.fromhex('00df00bf'));u.emu_start(0x10011,0x10014,count=2)
 return dict(regs=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_CPSR]],ram=bytes(u.mem_read(0x10000,4096)).hex(),calls=calls,pending=pending),elapsed
a,t=run(False);b,v=run(True);assert a==b and b['calls']['intr']==1
# An owned-looking callback with different code invalidates the whole candidate
# set before any hook is removed; callback names alone never authorize cleanup.
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);event=dict(fault_pc='0x10000',access={},native_retry=dict(completed=True));g=dict(u=u,translation_abort_events=[event],kernel_instruction_estimate=42,kernel_debug_events=[],out={})
good=FunctionType(expected_code(),g,'watch_retry');good.__qualname__='kernel_exception.<locals>.watch_retry'
bad=FunctionType((lambda *args:None).__code__,g,'watch_retry');bad.__qualname__=good.__qualname__
u.hook_add(UC_HOOK_CODE,good,event);u.hook_add(UC_HOOK_CODE,bad,event);before=tuple(u._callbacks)
try:apply_plan(g,dict(plan_id='bad-source',checkpoint_instructions=42))
except ValueError:pass
else:raise AssertionError('Callback source mismatch accepted')
assert tuple(u._callbacks)==before and 'legacy_observer_retired' not in event['native_retry']
Path('outputs/verification/legacy-retry-cleanup-controls.json').write_text(json.dumps(dict(passed=True,owned_completed_observers_retired=20,owned_nonretry_alignment_observers_retired=4,pending_foreign_unrelated_memory_and_interrupt_hooks_preserved=True,native_registers_ram_and_calls_identical=True,baseline_seconds=t,cleanup_seconds=v,scope='Pinned SDK read-only metadata plus public hook_del; no native instruction skipping'),indent=2));print('Owned observer retirement verified; pending/foreign/device/IRQ hooks and native state preserved')
