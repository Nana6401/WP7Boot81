import sys,time,collections,json,statistics
from types import SimpleNamespace,FunctionType
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from live_instruction_target import target_code
from native_block_observer import NativeObserver

def run(native,case='normal',count=100000):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'));u.mem_write(0x10100,b'KEEP');u.reg_write(UC_ARM_REG_CPSR,0x73)
 class Gic:
  def __init__(self):self.lines=[]
  def set_line(self,n,v):self.lines.append((n,v))
  def next_irq(self):return 18
 g=dict(u=u,time=time,UC_ARM_REG_CPSR=UC_ARM_REG_CPSR,kernel_blocks=collections.deque(maxlen=64),timer_irq_request=None,timer_irq_poll_blocks=0,stop_reason_override=None,kernel_instruction_estimate=0,kernel_instruction_target=999 if case=='target' else 2000000,live_pause_checker=(lambda:True) if case=='pause' else None,kernel_wall_started=time.perf_counter(),options=SimpleNamespace(kernel_time_limit=-1 if case=='watchdog' else 60,deliver_timer_irqs=case in ['irq','irq_bound'],max_timer_irqs=0 if case=='irq_bound' else 10),timer_irq_events=[],qcom_timer_banks={0x0208a000:SimpleNamespace(dgt=SimpleNamespace(poll_irq=lambda:False),gpt=SimpleNamespace(poll_irq=lambda:True))},gic_model=Gic(),kernel_tb_counts={},instruction_clock=InstructionClock(hz=700000000 if case in ['fraction','handoff'] else 1000000000),kernel_debug_events=[],out={})
 faults=[];mmio=[];irq_event=None;cpu_error=None
 if case=='arm':
  u.mem_map(0x11000,4096);u.mem_write(0x10000,bytes.fromhex('0048004700100100'));u.mem_write(0x11000,bytes.fromhex('011081e200009fe510ff2fe101000100'))
 if case in ['fault','mmio']:
  u.mem_write(0x10000,bytes.fromhex('01680132fce7'));u.reg_write(UC_ARM_REG_R0,0x90000)
  if case=='fault':
   def missing(uc,access,address,size,value,data):faults.append([access,address,size,value,g['instruction_clock'].now()]);return False
   u.hook_add(UC_HOOK_MEM_READ_UNMAPPED,missing)
  else:
   def read(uc,off,size,data):
    value=g['instruction_clock'].now();mmio.append(value);return value
   u.mmio_map(0x90000,4096,read,None,None,None)
 if case=='irq_native':
  from gicv2_model import GicV2
  from qcom_timer_model import QcomTimerBank
  from elftools.elf.elffile import ELFFile
  u.mem_map(0x20000,0x40000)
  with open('work/timer_irq_fixture.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
  gic=GicV2(1);bank=QcomTimerBank(g['instruction_clock'].now);bank.write32(4,1)
  gic.access(gic.DIST,4,True,1);gic.access(gic.CPU,4,True,1);gic.access(gic.DIST+0x100,4,True,1<<18)
  u.mmio_map(gic.CPU,4096,lambda uc,o,s,d:gic.access(gic.CPU+o,s),None,lambda uc,o,s,v,d:gic.access(gic.CPU+o,s,True,v),None)
  def timer_write(uc,o,s,v,d):bank.write32(o,v);gic.set_line(18,bank.gpt.poll_irq())
  u.mmio_map(0x0208a000,4096,None,None,timer_write,None)
  g['gic_model']=gic;g['qcom_timer_banks']={0x0208a000:bank};g['options'].deliver_timer_irqs=True
  u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl|1<<30)&~(1<<13))
  u.reg_write(UC_ARM_REG_CPSR,0x12);u.reg_write(UC_ARM_REG_SP,0x41000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x51000)
 g['kernel_block']=FunctionType(target_code(),g,'kernel_block')
 old_handle=None
 if case=='handoff':
  old_handle=u.hook_add(UC_HOOK_BLOCK,g['kernel_block']);u.emu_start(0x10001,0x10800,count=1001)
 if native:
  observer=NativeObserver(g);observer.attach()
  if old_handle is not None:u.hook_del(old_handle)
 elif old_handle is None:u.hook_add(UC_HOOK_BLOCK,g['kernel_block'])
 started=time.perf_counter()
 try:u.emu_start((u.reg_read(UC_ARM_REG_PC)|1) if case=='handoff' else 0x10001,0x10800,count=count)
 except UcError as e:cpu_error=e.errno
 elapsed=time.perf_counter()-started
 if native:observer.sync(True)
 if case=='irq_native':
  from arm_irq_entry import enter_irq
  assert g['timer_irq_request']==18;g['timer_irq_request']=None;irq_event=enter_irq(u)
  u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=1000)
  if native:observer.sync(True)
  assert gic.acknowledgements==[18] and gic.eois==[18] and int.from_bytes(u.mem_read(0x30000,4),'little')==18
 clock=g['instruction_clock'];clock.advance_wait(10000)
 result=dict(registers=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_CPSR]],ram=bytes(u.mem_read(0x10000,4096)).hex(),count=g['kernel_instruction_estimate'],clock=[clock.ns,clock.instructions,clock.fraction,clock.wait_advances,clock.hz],stop=g['stop_reason_override'],irq=g['timer_irq_request'],lines=getattr(g['gic_model'],'lines',None),poll_blocks=g['timer_irq_poll_blocks'],pcs=list(g['kernel_blocks']),cpu_error=cpu_error,faults=faults,mmio=mmio,irq_event=irq_event)
 if case=='irq_native':result.update(gic=[gic.acknowledgements,gic.eois,gic.pending,gic.active,gic.levels],timer=[bank.gpt.match,bank.gpt.last_check,bank.gpt.value,bank.gpt.epoch,bank.gpt.irq_pending],irq_ram=bytes(u.mem_read(0x30000,0x22000)).hex())
 if native:observer.detach()
 result['cache']=dict(g['kernel_tb_counts'])
 return result,elapsed

times=[[],[]];cases=[]
for case in ['normal','fraction','target','pause','watchdog','irq','irq_bound','arm','fault','mmio','irq_native','handoff']:
 a,t=run(False,case);b,v=run(True,case)
 assert a==b,(case,{k:(a[k],b[k]) for k in a if a[k]!=b[k]})
 cases.append(case)
for _ in range(3):
 a,t=run(False,count=1000000);b,v=run(True,count=1000000);assert a==b;times[0].append(t);times[1].append(v)
result=dict(passed=True,identical_native_cpu_ram_clock_trace_counts_and_control_paths=cases,python_seconds=times[0],native_seconds=times[1],median_fixture_speed_ratio=statistics.median(times[0])/statistics.median(times[1]),scope='Controlled host observer equivalence benchmark; not an actual-run performance claim')
Path('outputs/verification/native-block-observer-tests-20261120.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
