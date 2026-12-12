import sys,time,collections
from types import FunctionType,SimpleNamespace
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from compact_block_trace import function_code
from live_instruction_target import apply_plan
from qcom_mmcc_config import MmccConfig,BASE

for target in [1,2,3,99,1000]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'));u.reg_write(UC_ARM_REG_CPSR,0x73)
 g=dict(u=u,time=time,UC_ARM_REG_CPSR=UC_ARM_REG_CPSR,kernel_blocks=collections.deque(maxlen=64),timer_irq_request=None,timer_irq_poll_blocks=0,stop_reason_override=None,kernel_instruction_estimate=0,live_pause_checker=None,kernel_wall_started=time.perf_counter(),options=SimpleNamespace(kernel_time_limit=60,deliver_timer_irqs=False),kernel_tb_counts={},instruction_clock=InstructionClock(),kernel_debug_events=[],out={})
 g['kernel_block']=FunctionType(function_code(True),g,'kernel_block');before=bytes(u.mem_read(0x10000,4096));apply_plan(g,dict(expected_estimate=0,target=target))
 assert bytes(u.mem_read(0x10000,4096))==before
 u.hook_add(UC_HOOK_BLOCK,g['kernel_block']);u.emu_start(0x10001,0x10800,count=10000)
 assert g['stop_reason_override']=='Requested estimated instruction target reached'
 assert target<=g['kernel_instruction_estimate']<=target+1
 assert u.reg_read(UC_ARM_REG_R0)*2==g['kernel_instruction_estimate']
 assert bytes(u.mem_read(0x10000,4096))==before
 # A further resume cannot execute another guest instruction.
 count=g['kernel_instruction_estimate'];r0=u.reg_read(UC_ARM_REG_R0)
 u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=100)
 assert g['kernel_instruction_estimate']==count and u.reg_read(UC_ARM_REG_R0)==r0

u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096)
# str r1,[r0]; ldr r2,[r0]; bx lr -- native MMIO callbacks.
u.mem_write(0x10000,bytes.fromhex('016002687047'));m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
for offset in [0x208,0x20c,0x210]:
 u.reg_write(UC_ARM_REG_R0,BASE+offset);u.reg_write(UC_ARM_REG_R1,0);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=3);assert u.reg_read(UC_ARM_REG_R2)==0
for offset,size,write,value in [(0x214,4,False,0),(0x210,2,True,0),(0x210,4,True,1),(0x211,4,False,0)]:
 try:m.access(offset,size,write,value)
 except RuntimeError:pass
 else:raise AssertionError('Unsupported MMCC access accepted')
assert len(m.record['accesses'])==6
print('PASS: native instruction-target boundary/retention tests (5 targets); native MMCC register round-trips and fail-closed controls')
