"""MMC-only idle card profile: SD IF_COND has no response, timed host failure."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-sdcc-mmc-idle.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1457269572 or g.get('kernel_debug_events') or m.pending_command is not None or m.regs[8]!=0x1aa or not m.command_events or m.command_events[-1]['command']!=0:raise ValueError('MMC idle checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x448 or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+12,True,4).get('physical_address')!='0x1240000c':raise ValueError('Unexpected SD IF_COND store')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.status_flags,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import qcom_sdcc_idle
 cls=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('poll','write'):getattr(type(m),name).__code__=getattr(cls,name).__code__
 m.record['card_profile']=dict(kind='Declared virtual MMC-only idle card, not physical device identity',sd_if_cond='No response in MMC idle state; host CMDTIMEOUT',response_timeout_ns=160000,latency_origin='Virtual64-cycle response window at current modeled400kHz; timing assumption, not measured silicon')
 g['out']['sdcc_mmc_idle_upgrade']=dict(fix=60,checkpoint=g['kernel_instruction_estimate'],scope=m.record['card_profile'])
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
