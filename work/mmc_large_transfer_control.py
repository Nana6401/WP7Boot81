"""Extend only tested simulator bounds at the saved 128KiB request."""
import copy,importlib,json
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).with_name('live-mmc-large-transfer.json')
def apply_plan(g):
 if not PLAN.exists():return
 plan=json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];c=m.card;e=m.dma_backend
 expected={1827090974:131072,1865752798:154112,1865752800:154112,2806773729:1048576}
 count=g['kernel_instruction_estimate']
 if count not in expected or plan.get('expected_estimate')!=count or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x200a or m.regs[0x28]!=expected[count] or g.get('kernel_debug_events') or e.stage is not None or e.queue is not None:raise ValueError('Large transfer request checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'],copy.deepcopy((m.regs,m.pending_command,m.pending_busy,m.dml.regs,c.state,c.storage.overlay,c.storage.record,e.stage,e.queue,e.payload,e.write_request,e.bam.state,e.bam.pipes,e.bam.fifos,g['gic_model'].pending,g['gic_model'].active,g['gic_model'].levels)))
 before=state()
 for obj,module,cls,names in ((m,'qcom_sdcc_idle','SdccIdle',('write',)),(m.dml,'sdcc_dml','Dml',('access',)),(c,'virtual_mmc_identification','MmcIdentification',('prepare',)),(c.storage,'mmc_cow_disk','CowDisk',('bounds',)),(e,'sdcc_bam_read','BamRead',('start','doorbell'))):
  updated=getattr(importlib.reload(importlib.import_module(module)),cls)
  for name in names:getattr(type(obj),name).__code__=getattr(updated,name).__code__
 assert before==state()
 g['out']['large_transfer_upgrade']=dict(fix=77,checkpoint=count,max_bytes=1048576,max_descriptors=256,descriptor_size_bits=16,base_image_writes=False,scope=__doc__,source='https://raw.githubusercontent.com/torvalds/linux/master/drivers/mmc/host/mmci_qcom_dml.c')
 PLAN.rename(PLAN.with_name(f'live-mmc-large-transfer-{count}.applied.json'))
