"""Small actual ARM CPU program for live-runtime controls, not a firmware probe."""
from pathlib import Path
from types import SimpleNamespace
import argparse,json
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
instruction_clock=InstructionClock()
parser=argparse.ArgumentParser();parser.add_argument('--report-name',required=True);args=parser.parse_args()
root=Path.cwd();options=SimpleNamespace(kernel_instructions=10000,instruction_clock=True,report_name=args.report_name)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096)
u.mem_write(0x10000,bytes.fromhex('0130fde7'));u.mem_write(0x10080,b'KEEP')
ram=0x10000;kernel_entry=dict(image_base='0x10000');kernel_debug_events=[];kernel_chunk_progress=[];timer_irq_events=[];timer_irq_request=None;irq_resume_count=0
out=dict(stop_reason='Bounded kernel instruction probe completed',scope='Native CPU continuation fixture, not OS execution');kernel_instruction_estimate=0
live_pause_checker=None
def kernel_block(uc,address,size,data):
 global kernel_instruction_estimate,stop_reason_override
 kernel_instruction_estimate+=1
 instruction_clock.advance_instructions(1)
 if live_pause_checker is not None and live_pause_checker():
  stop_reason_override='Live probe paused by user request';uc.emu_stop()
u.hook_add(UC_HOOK_CODE,kernel_block)
# Production probe already has a global block hook before any continuation.
u.hook_add(UC_HOOK_BLOCK,lambda uc,address,size,data:None)
u.emu_start(0x10001,0x10800,count=20)
kernel_chunk_progress.append(dict(chunk=1,estimated_kernel_instructions=kernel_instruction_estimate))
hal_acpi_state=None
out['kernel_instruction_estimate']=kernel_instruction_estimate
out['r0']=u.reg_read(UC_ARM_REG_R0);out['pc']=hex(u.reg_read(UC_ARM_REG_PC));out['sentinel']=bytes(u.mem_read(0x10080,4)).decode()
(root/'outputs/bootloader/analysis'/options.report_name).write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
