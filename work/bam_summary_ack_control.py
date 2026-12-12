"""Donor HAL acknowledges source bitmap atf98, then clears each pipe's status."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-bam-summary-ack.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];b=m.dma_backend.bam;ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1812134212 or g.get('kernel_debug_events') or u.reg_read(UC_ARM_REG_PC)!=0x803ae7f8 or u.reg_read(UC_ARM_REG_R3)!=1 or b.pipes[0]['irq_status']!=0x21 or m.card.storage.record['dirty_bytes']!=4096:raise ValueError('BAM source acknowledgement mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),copy.deepcopy((b.state,b.pipes,b.fifos,ic.pending,ic.active,ic.levels,m.card.storage.overlay)))
 before=state()
 import qcom_bam_control
 type(b).write.__code__=importlib.reload(qcom_bam_control).BamControl.write.__code__
 g['out']['bam_summary_ack_upgrade']=dict(fix=76,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,origin='Original QCHalExtQ8x60Bam.dll routine17a8; no pipe completion injected or cleared by summary acknowledgement')
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
