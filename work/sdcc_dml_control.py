"""Add the verified DML aperture within the existing SDCC page."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R4,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-sdcc-dml.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1512996178 or g.get('kernel_debug_events') or hasattr(m,'dml') or u.reg_read(UC_ARM_REG_PC)!=0x803ae690 or u.reg_read(UC_ARM_REG_R1)!=1 or describe_mapping(u,u.reg_read(UC_ARM_REG_R4)+8,True,4).get('physical_address')!='0x12400808':raise ValueError('DML reset checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 import qcom_sdcc_idle
 cls=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(cls,name).__code__
 from sdcc_dml import Dml
 m.dml=Dml();m.record['dml']=m.dml.record
 g['out']['sdcc_dml_upgrade']=dict(fix=67,checkpoint=g['kernel_instruction_estimate'],scope=m.dml.record['scope'])
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_bit5_plan(g):
 path=PLAN.with_name('live-dml-bit5.json')
 if not path.exists():return
 u=g['u'];m=g['sdcc_idle'].dml
 if g['kernel_instruction_estimate']!=1512996202 or u.reg_read(UC_ARM_REG_PC)!=0x803ae6ae or m.regs[0]!=0 or m.producer_active or m.consumer_active:raise ValueError('DML bit5 checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 import sdcc_dml
 type(m).access.__code__=importlib.reload(sdcc_dml).Dml.access.__code__
 m.record['opaque_config_bit5']='Donor initialization bit5 latch; physical identity unconfirmed. No transfer/ready/completion effect inferred.'
 g['out']['dml_bit5_scope']=m.record['opaque_config_bit5']
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs))
 path.rename(path.with_suffix('.applied.json'))
