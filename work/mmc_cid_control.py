"""Explicit synthetic WPBOOT card identity; not a Lumia CID or validated storage."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-cid.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];card=m.card;ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1457381898 or g.get('kernel_debug_events') or card.state!='ready' or hasattr(card,'cid') or m.pending_command is not None or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x4c2:raise ValueError('MMC CID checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),card.state,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import virtual_mmc_identification,qcom_sdcc_idle
 updated=importlib.reload(virtual_mmc_identification);host=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('prepare','complete'):getattr(type(card),name).__code__=getattr(updated.MmcIdentification,name).__code__
 for name in ('write',):getattr(type(m),name).__code__=getattr(host,name).__code__
 card.rca=0;card.cid=updated.synthetic_cid();card.csd=updated.synthetic_csd()
 card.record['identity']=dict(product='WPBOOT',origin='Explicit synthetic virtual MMC identity; not extracted from phone or firmware',cid_words=card.cid,csd_words=card.csd,storage_transfer_backend=False)
 g['out']['mmc_cid_upgrade']=dict(fix=62,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,identity=card.record['identity'])
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
