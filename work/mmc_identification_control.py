"""Attach an explicit virtual MMC identification state to the host controller."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-identification.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1457280231 or g.get('kernel_debug_events') or getattr(m,'card',None) is not None or m.pending_command is not None:raise ValueError('MMC identification checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x445 or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+12,True,4).get('physical_address')!='0x1240000c':raise ValueError('Unexpected SDIO probe')
 resets=[e for e in m.command_events if e['command']==0]
 if not resets:raise ValueError('No observed CMD0 reset')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.status_flags,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import qcom_sdcc_idle
 cls=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('poll','read','write','reset'):getattr(type(m),name).__code__=getattr(cls,name).__code__
 from virtual_mmc_identification import MmcIdentification
 m.record['scope']=qcom_sdcc_idle.__doc__
 m.card=MmcIdentification(g['instruction_clock'].now,resets[-1]['completed_ns']);m.responses=[0]*4;m.response_command=0;m.record['card_identification']=m.card.record
 g['out']['mmc_identification_upgrade']=dict(fix=61,checkpoint=g['kernel_instruction_estimate'],scope=m.card.record['scope'])
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
