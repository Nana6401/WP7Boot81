"""Read one real immutable FFU sector through native CMD17 and draining PIO."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state,sha_file
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-sector-read.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];card=m.card;ic=g['gic_model'];disk=card.media
 if g['kernel_instruction_estimate']!=1512884241 or g.get('kernel_debug_events') or card.state!='transfer' or m.pending_command is not None or m.regs[8]!=512 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x450:raise ValueError('MMC block-length checkpoint mismatch')
 if disk is not g['disk'] or not disk.info['read_only'] or sha_file(disk.path)!=disk.info['source_sha256']:raise ValueError('Immutable FFU backup changed')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),bytes(card.ext_csd),card.state,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import virtual_mmc_identification,qcom_sdcc_idle
 cls=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(card).prepare.__code__=cls.prepare.__code__;type(card).finish_read=cls.finish_read
 for name in ('write','read'):getattr(type(m),name).__code__=getattr(host,name).__code__
 card.record['sector_reads']=dict(enabled=True,command=17,block_bytes=512,backing='Existing verified read-only FFU disk view',source_sha256=disk.info['source_sha256'],writes=False,dma=False)
 g['out']['mmc_sector_read_upgrade']=dict(fix=66,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,block_length_command=16,media=card.record['sector_reads'])
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
