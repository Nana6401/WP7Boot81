"""Native guest writes land only in a checkpointed overlay; FFU backup unchanged."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state,sha_file
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R4,UC_ARM_REG_R2
from arm_fault_diagnostics import describe_mapping
PLAN=Path(__file__).resolve().parent/'live-mmc-cow-write.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];c=m.card;e=m.dma_backend;d=m.dml;b=e.bam
 if g['kernel_instruction_estimate']!=1812123684 or g.get('kernel_debug_events') or c.state!='transfer' or hasattr(c,'storage') or e.stage is not None or e.queue is not None or d.regs[0]!=0x14 or d.regs[0x18]!=4096 or m.regs[0x28]!=4096 or u.reg_read(UC_ARM_REG_PC)!=0x803ae6f8 or describe_mapping(u,u.reg_read(UC_ARM_REG_R4)+16,True,4).get('physical_address')!='0x12400810':raise ValueError('MMC consumer COW checkpoint mismatch')
 if c.media is not g['disk'] or sha_file(c.media.path)!=c.media.info['source_sha256']:raise ValueError('Immutable FFU source changed')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),c.state,copy.deepcopy((d.regs,b.state,b.pipes,b.fifos,e.stage,e.queue,e.payload)))
 before=state()
 import virtual_mmc_identification,qcom_sdcc_idle,sdcc_bam_read
 card=importlib.reload(virtual_mmc_identification).MmcIdentification;host=importlib.reload(qcom_sdcc_idle).SdccIdle;engine=importlib.reload(sdcc_bam_read).BamRead
 for name in ('prepare','complete'):getattr(type(c),name).__code__=getattr(card,name).__code__
 for name in ('write','read','poll'):getattr(type(m),name).__code__=getattr(host,name).__code__
 for name in ('start','doorbell','submit_payload','poll','cancel'):getattr(type(e),name).__code__=getattr(engine,name).__code__
 type(e).submit_write=engine.submit_write;e.write_request=None
 from mmc_cow_disk import CowDisk
 c.storage=CowDisk(c.media);c.record['cow_storage']=c.storage.record;e.record['scope']=sdcc_bam_read.__doc__;e.record['bytes_read_from_ram']=0
 g['out']['mmc_cow_write_upgrade']=dict(fix=74,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,commands=[24,25],max_transfer_bytes=65536,max_dirty_bytes=c.storage.max_dirty_bytes,base_sha256=c.media.info['source_sha256'],base_image_writes=False)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_order_plan(g):
 import mmc_large_transfer_control
 mmc_large_transfer_control.apply_plan(g)
 path=PLAN.with_name('live-mmc-write-order.json')
 if not path.exists():return
 u=g['u'];m=g['sdcc_idle'];e=m.dma_backend;c=m.card
 if g['kernel_instruction_estimate']!=1812125428 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x1459 or m.regs[0x2c]!=0x2000 or m.regs[0x28]!=4096 or m.dml.regs[0]!=0x14 or e.stage!=dict(pipe=0,bytes=4096,direction='write') or e.queue is not None or e.write_request is not None or c.storage.overlay or c.state!='transfer':raise ValueError('MMC write ordering checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),dict(c.storage.overlay),copy.deepcopy((e.stage,e.queue,e.payload,e.write_request,e.bam.state,e.bam.pipes,e.bam.fifos,g['gic_model'].pending,g['gic_model'].active,g['gic_model'].levels)))
 before=state()
 import qcom_sdcc_idle,sdcc_bam_read
 host=importlib.reload(qcom_sdcc_idle).SdccIdle;engine=importlib.reload(sdcc_bam_read).BamRead
 type(m).write.__code__=host.write.__code__;type(e).poll.__code__=engine.poll.__code__
 g['out']['mmc_write_order_fix']=dict(fix=75,checkpoint=g['kernel_instruction_estimate'],scope='CPSM write response may precede DPSM/DMA enable; preserve the already-native consumer stage and wait for descriptors plus enable. No device input replay, CPU/RAM/time/count/IRQ/media changes.',native_stage=dict(e.stage))
 assert before==state()
 path.rename(path.with_suffix('.applied.json'))
