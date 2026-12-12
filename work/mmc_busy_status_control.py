"""CMD13 PROGENA observes existing DAT0 busy; it does not program the card."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-busy-status.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1784148223 or g.get('kernel_debug_events') or m.pending_command is not None or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0xc4d:raise ValueError('MMC busy status checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state,copy.deepcopy(m.pending_busy))
 import virtual_mmc_identification,qcom_sdcc_idle
 card=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(m.card).prepare.__code__=card.prepare.__code__
 for name in ('write','poll'):getattr(type(m),name).__code__=getattr(host,name).__code__
 g['out']['mmc_busy_status_upgrade']=dict(fix=70,checkpoint=g['kernel_instruction_estimate'],scope=__doc__)
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state,copy.deepcopy(m.pending_busy))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
