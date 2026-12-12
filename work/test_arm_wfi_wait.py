import sys,time
from types import SimpleNamespace
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from qcom_timer_model import QcomTimerBank
from gicv2_model import GicV2
from arm_wfi_wait import WfiWait
from arm_irq_entry import enter_irq

def fixture(masked=True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x30000)
 u.mem_write(0x19c9a,bytes.fromhex('bff34f8f30bfbde80088'));u.mem_write(0x21000,bytes.fromhex('62b607247047'))
 u.mem_write(0x30000,(0x12345678).to_bytes(4,'little')+(0x21001).to_bytes(4,'little'))
 u.reg_write(UC_ARM_REG_CPSR,0xf3 if masked else 0x73);u.reg_write(UC_ARM_REG_SP,0x30000)
 clock=InstructionClock();bank=QcomTimerBank(clock.now);bank.dgt.set_enable(0);bank.gpt.program_match(100)
 gic=GicV2(1);gic.access(gic.DIST,4,True,1);gic.access(gic.CPU,4,True,1);gic.access(gic.DIST+0x100,4,True,1<<18)
 g=dict(u=u,hal_base=0x10000,instruction_clock=clock,qcom_timer_banks={0x0208a000:bank},gic_model=gic,kernel_wall_started=time.perf_counter(),options=SimpleNamespace(kernel_time_limit=60,max_timer_irqs=100),timer_irq_events=[],timer_irq_request=None,stop_reason_override=None)
 return g,WfiWait(g)

for masked in (False,True):
 g,m=fixture(masked);u=g['u'];m.begin_slice();u.emu_start(0x19c9b,0x22000,count=100)
 assert u.reg_read(UC_ARM_REG_PC)==0x19ca0 and m.seen
 regs=[u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R4,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_CPSR,UC_ARM_REG_PC)]
 memory=bytes(u.mem_read(0x10000,0x30000));assert m.after_slice()
 assert regs==[u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R4,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_CPSR,UC_ARM_REG_PC)]
 assert bytes(u.mem_read(0x10000,0x30000))==memory
 assert g['instruction_clock'].now()==3051758 and g['instruction_clock'].instructions==0
 assert g['gic_model'].next_irq()==18 and not g['gic_model'].acknowledgements
 assert g['timer_irq_request']==(None if masked else 18)
 if masked:
  assert enter_irq(u) is None
  u.emu_start(0x19ca1,0x21002,count=10)
  assert not u.reg_read(UC_ARM_REG_CPSR)&0x80 and u.reg_read(UC_ARM_REG_PC)==0x21002
 assert enter_irq(u) is not None
 assert m.record['events'][0]['woke']

# Already-pending source wakes without advancing time or acknowledging it.
g,m=fixture();g['instruction_clock'].advance_wait(1000000);g['instruction_clock'].advance_wait(1000000);g['instruction_clock'].advance_wait(1000000);g['instruction_clock'].advance_wait(100000)
m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100);start=g['instruction_clock'].now();assert m.after_slice();assert g['instruction_clock'].now()==start

# Disabled source, masked distributor, pause and source signature fail closed.
g,m=fixture();g['qcom_timer_banks'][0x0208a000].gpt.set_enable(0);m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100)
try:m.after_slice();raise AssertionError('Disabled source accepted')
except RuntimeError as e:assert 'no enabled' in str(e)
g,m=fixture();g['gic_model'].access(GicV2.DIST,4,True,0);m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100)
try:m.after_slice();raise AssertionError('Masked distributor accepted')
except RuntimeError as e:assert 'one virtual second' in str(e)
assert g['timer_irq_request'] is None and not m.record['events'][-1]['woke']
g,m=fixture();g['live_pause_checker']=lambda:True;m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100);assert not m.after_slice();assert g['instruction_clock'].now()==0
assert m.waiting
g['live_pause_checker']=lambda:False;g['stop_reason_override']=None
assert m.after_slice() and not m.waiting and g['instruction_clock'].now()==3051758
g,m=fixture();calls=[0]
def partial_pause():calls[0]+=1;return calls[0]>=2
g['live_pause_checker']=partial_pause;m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100)
assert not m.after_slice() and m.waiting and m.record['idle_nanoseconds']==1000000
g['live_pause_checker']=lambda:False;g['stop_reason_override']=None
assert m.after_slice() and m.record['idle_nanoseconds']==3051758
g,m=fixture();g['u'].mem_write(0x19c9e,bytes.fromhex('10bf'))
try:WfiWait(g);raise AssertionError('Changed instruction accepted')
except ValueError:pass
g,m=fixture();m.begin_slice();assert not m.after_slice() and not m.record['events']
g,m=fixture()
for _ in range(1100):
 m.begin_slice();g['u'].emu_start(0x19c9f,0x22000,count=100);assert m.after_slice()
assert m.record['wake_count']==1100 and len(m.record['events'])==128 and m.record['timed_wake_count']==1
print('Native WFI halt, deadline wake, masked/unmasked IRQ, native unmask, CPU/RAM preservation, pending source, disabled/masked source, pause and signature guards passed')
