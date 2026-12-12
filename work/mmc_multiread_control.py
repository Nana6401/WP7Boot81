"""Bounded CMD18 block reads and native CMD12/CMD23 state transitions."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-multiread.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];c=m.card;e=m.dma_backend
 if g['kernel_instruction_estimate']!=1784001081 or g.get('kernel_debug_events') or c.state!='transfer' or m.regs[0x28]!=8192 or m.regs[0x2c]!=0x2002 or e.stage is not None or e.queue is not None or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x200a:raise ValueError('MMC8KiB DMA checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),c.state,copy.deepcopy(e.record))
 import virtual_mmc_identification,qcom_sdcc_idle
 cls=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('prepare','complete','finish_read'):getattr(type(c),name).__code__=getattr(cls,name).__code__
 for name in ('write','poll','read'):getattr(type(m),name).__code__=getattr(host,name).__code__
 c.block_count=0;c.multi_read=False;c.auto_stop=False
 c.record['multi_block_reads']=dict(commands=[18,12,23],max_bytes=65536,sector_bytes=512,source='Same immutable FFU view',writes=False)
 g['out']['mmc_multiread_upgrade']=dict(fix=69,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,max_bytes=65536)
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),c.state,copy.deepcopy(e.record))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
