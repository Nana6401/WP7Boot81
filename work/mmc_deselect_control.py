"""Native CMD7(arg0) deselection has no response and returns card to standby."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-deselect.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1457631236 or g.get('kernel_debug_events') or m.card.state!='transfer' or m.pending_command is not None or m.regs[8]!=0 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x407:raise ValueError('MMC deselection checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 import virtual_mmc_identification,qcom_sdcc_idle
 cls=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(m.card).prepare.__code__=cls.prepare.__code__
 for name in ('write','poll'):getattr(type(m),name).__code__=getattr(host,name).__code__
 g['out']['mmc_deselect_upgrade']=dict(fix=64,checkpoint=g['kernel_instruction_estimate'],scope=__doc__)
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
