import sys,time,collections,json,statistics
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from compact_block_trace import function_code,apply_plan

def run(compact,case='normal',count=100000):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'));u.mem_write(0x10100,b'KEEP');u.reg_write(UC_ARM_REG_CPSR,0x73)
 class Gic:
  def __init__(self):self.lines=[]
  def set_line(self,n,v):self.lines.append((n,v))
  def next_irq(self):return 18
 g=dict(u=u,time=time,UC_ARM_REG_R0=UC_ARM_REG_R0,UC_ARM_REG_LR=UC_ARM_REG_LR,UC_ARM_REG_CPSR=UC_ARM_REG_CPSR,kernel_blocks=collections.deque(maxlen=64),timer_irq_request=None,timer_irq_poll_blocks=0,stop_reason_override=None,kernel_instruction_estimate=0,live_pause_checker=(lambda:True) if case=='pause' else None,kernel_wall_started=time.perf_counter(),options=SimpleNamespace(kernel_time_limit=-1 if case=='watchdog' else 60,deliver_timer_irqs=case in ['irq','irq_bound'],max_timer_irqs=0 if case=='irq_bound' else 10),timer_irq_events=[],qcom_timer_banks={0x0208a000:SimpleNamespace(dgt=SimpleNamespace(poll_irq=lambda:False),gpt=SimpleNamespace(poll_irq=lambda:True))},gic_model=Gic(),kernel_tb_counts={},instruction_clock=InstructionClock(),kernel_debug_events=[],out={})
 from types import FunctionType
 g['kernel_block']=FunctionType(function_code(),g,'kernel_block')
 if compact:
  before=(u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x10000,4096)))
  apply_plan(g,dict(plan_id='fixture',checkpoint_instructions=0));assert before==(u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x10000,4096)))
 u.hook_add(UC_HOOK_BLOCK,g['kernel_block']);started=time.perf_counter();u.emu_start(0x10001,0x10800,count=count);elapsed=time.perf_counter()-started
 return dict(registers=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_CPSR]],ram=bytes(u.mem_read(0x10000,4096)).hex(),count=g['kernel_instruction_estimate'],clock=vars(g['instruction_clock']),stop=g['stop_reason_override'],irq=g['timer_irq_request'],lines=g['gic_model'].lines,poll_blocks=g['timer_irq_poll_blocks'],pcs=[e['pc'] for e in g['kernel_blocks']]),elapsed
times=[[],[]]
for i in range(3):
 a,t=run(False);b,v=run(True);assert a==b;times[0].append(t);times[1].append(v)
cases=[]
for case in ['pause','watchdog','irq','irq_bound']:
 a,_=run(False,case);b,_=run(True,case);assert a==b;cases.append(case)
result=dict(passed=True,native_registers_ram_instruction_counts_and_clock_identical=True,control_paths_identical=cases,original_seconds=times[0],compact_seconds=times[1],median_speed_ratio=statistics.median(times[0])/statistics.median(times[1]),scope='Host trace sampling only; benchmark gain is not a real-run performance claim')
Path('outputs/verification/compact-block-trace-controls-20261119.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
