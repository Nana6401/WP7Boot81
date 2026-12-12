"""Checkpoint-bound addition of one observed reserved-field write pattern."""
import json,importlib
from pathlib import Path
PLAN=Path(__file__).with_name('live-ijpeg-padding-5000m.json')
def apply_plan(g):
 if not PLAN.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
 from arm_fault_diagnostics import describe_mapping
 from checkpoint_codec import architectural_state,device_fingerprints
 u=g['u'];m=g['mmcc_model'].ijpeg_clock
 if json.loads(PLAN.read_text())!={'count':4853146691} or g['kernel_instruction_estimate']!=4853146691 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xfa7700 or g.get('kernel_debug_events'):raise ValueError('IJPEG padding boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000a0' or m.registers[0x98]&5:raise ValueError('IJPEG mapping or disabled-state mismatch')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 source=importlib.reload(__import__('mmcc_ijpeg_clock'))
 type(m).write.__code__=source.IjpegClock.write.__code__
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['ijpeg_padding_5000m']=dict(count=g['kernel_instruction_estimate'],raw='0xfa7700',effective='0xfa7000',scope='Additional explicitly observed NS11:8=0x700 write-ignore convention. Defined source, divider, M/N and reset fields unchanged; no lock, engine, DMA or IRQ result. Other partial padding patterns remain rejected.')
 PLAN.rename(PLAN.with_suffix('.applied.json'))
