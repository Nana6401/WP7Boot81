"""Bounded BAM diagnostic history; preserves all device/IRQ/DMA state."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC
PLAN=Path(__file__).resolve().parent/'live-bam-history.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];sd=g['sdcc_idle'];e=sd.dma_backend;b=e.bam;ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1784859495 or g.get('kernel_debug_events') or len(b.record['accesses'])!=2048 or u.reg_read(UC_ARM_REG_PC)!=0x803ae7c8:raise ValueError('BAM history checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),copy.deepcopy((b.state,b.pipes,b.fifos,ic.pending,ic.active,ic.levels,e.stage,e.queue,e.payload,e.deadline,sd.status_flags)))
 before=state()
 import qcom_bam_control
 cls=importlib.reload(qcom_bam_control).BamControl
 for name in ('log','write'):getattr(type(b),name).__code__=getattr(cls,name).__code__
 b.record.update(access_count=2048,events_retained_limit=2048)
 g['out']['bam_history_upgrade']=dict(fix=71,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,retained_accesses=2048,total_accesses_preserved=True)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_write_plan(g):
 path=PLAN.with_name('live-bam-history-write.json')
 if not path.exists():return
 u=g['u'];b=g['sdcc_idle'].dma_backend.bam
 if g['kernel_instruction_estimate']!=1784859495 or u.reg_read(UC_ARM_REG_PC)!=0x803ae7c8 or b.record['access_count']!=2048:raise ValueError('BAM history write update mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),b.record['access_count'])
 import qcom_bam_control
 type(b).write.__code__=importlib.reload(qcom_bam_control).BamControl.write.__code__
 assert before==(architectural_state(u),g['instruction_clock'].now(),b.record['access_count'])
 path.rename(path.with_suffix('.applied.json'))
