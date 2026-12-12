"""Virtual MMC bus-width/timing SWITCH with timed busy release and PROGDONE."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-switch.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];card=m.card;ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1512866720 or g.get('kernel_debug_events') or card.state!='transfer' or m.pending_command is not None or m.regs[8]!=0x03b70100 or card.ext_csd[183]!=0 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0xc46:raise ValueError('MMC SWITCH checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),bytes(card.ext_csd),card.state,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import virtual_mmc_identification,qcom_sdcc_idle
 cls=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(card).prepare.__code__=cls.prepare.__code__;type(card).complete.__code__=cls.complete.__code__;type(card).finish_busy=cls.finish_busy
 for name in ('write','poll','reset'):getattr(type(m),name).__code__=getattr(host,name).__code__
 m.pending_busy=None
 g['out']['mmc_switch_upgrade']=dict(fix=65,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,busy_ns=100000,latency_origin='Explicit virtual assumption; not measured phone timing',supported_ext_csd_bytes=[179,183,185],media_writes=False)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
