"""Declare no optional donor SDCC capabilities; no silicon identity spoof."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-sdcc-capabilities.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1455925406 or g.get('kernel_debug_events') or hasattr(m,'capabilities'):raise ValueError('SDCC capabilities checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc29c or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+0x70,False,4).get('physical_address')!='0x12400070':raise ValueError('Unexpected SDCC capabilities read')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 import qcom_sdcc_idle
 updated=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(m).read.__code__=updated.read.__code__;m.capabilities=0
 m.record['donor_capabilities']=dict(offset='0x70',value=0,scope='Declared virtual absence of optional donor feature flags; not measured silicon capabilities')
 g['out']['sdcc_capabilities_upgrade']=dict(fix=57,checkpoint=g['kernel_instruction_estimate'],scope=m.record['donor_capabilities'])
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
