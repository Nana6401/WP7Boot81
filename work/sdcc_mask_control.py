"""Declare no optional donor SDCC capabilities; no silicon identity spoof."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-sdcc-mask.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1455967791 or g.get('kernel_debug_events'):raise ValueError('SDCC capabilities checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+0x3c,True,4).get('physical_address')!='0x1240003c':raise ValueError('Unexpected SDCC capabilities read')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 import qcom_sdcc_idle
 updated=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(m).write.__code__=updated.write.__code__
 m.record['irq_mask_scope']='Completion/error mask0 bits 0..9/23 latched; no pending events in idle state; FIFO mask1 remains unsupported'
 g['out']['sdcc_mask_upgrade']=dict(fix=58,checkpoint=g['kernel_instruction_estimate'],scope=m.record['irq_mask_scope'])
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
