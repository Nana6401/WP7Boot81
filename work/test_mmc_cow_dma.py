import sys,io,struct,pickle
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from instruction_clock import InstructionClock
from gicv2_model import GicV2
from qcom_sdcc_idle import SdccIdle
from qcom_bam_control import BamControl
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
from mmc_cow_disk import CowDisk
from sdcc_bam_read import BamRead
length=int(sys.argv[1]) if len(sys.argv)>1 else 4096
class Media:
 size=2097152;info={'read_only':True}
 def open(self,mode):assert mode=='rb';return io.BytesIO(b'\xcc'*self.size)
c=InstructionClock();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x200000);u._native_restartable_ram_ranges=((0x10000,0x210000),);ic=GicV2(1);m=SdccIdle(c.now,ic);b=BamControl()
m.card=MmcIdentification(c.now);m.card.state='transfer';m.card.ext_csd=make_ext_csd(64);m.card.media=Media();m.card.storage=CowDisk(m.card.media);m.card.rca=1
g=dict(u=u,instruction_clock=c,gic_model=ic);e=BamRead(g,b,m);m.dma_backend=e;m.dml.backend=e;b.dma_backend=e
b.state.update(ctrl=2,irq_mask=3)
for n in (0,1):b.pipes[n].update(ctrl=0x22 if n==0 else 0x2a,irq_enable=0x21);b.fifos[n].update(desc_addr=0x11000+4096*n,desc_bytes=4096)
payload=bytes(range(256))*(length//256);u.mem_write(0x20000,payload)
def descriptors(base):
 parts=[(base+n,min(4096,length-n)) for n in range(0,length,4096)]
 return b''.join(struct.pack('<IHH',a,n,0xd000 if i==len(parts)-1 else 0x8000) for i,(a,n) in enumerate(parts))
u.mem_write(0x11000,descriptors(0x20000));doorbell=len(descriptors(0x20000))
def wr(o,v):m.write(u,o,4,v,None)
def cmd(word,arg):wr(0x38,0x7ffffff);wr(8,arg);wr(12,word);c.advance_wait(10000);m.poll()
wr(0,3);wr(4,0x9300);wr(0x3c,0x8007ff);cmd(0x457,length//512)
wr(0x28,length);wr(0x2c,0x2000)
for o,v in ((0,0x14),(0x18,4096),(0x1c,1)):m.dml.access(o,True,v)
m.dml.access(16,True,1);wr(0x2c,0x2000);assert e.stage is not None
cmd(0x1459,4);assert e.write_request is not None and e.deadline is None
b.write(u,0x1018,4,doorbell,None);wr(0x2c,0x2008);m.poll();assert e.deadline is None
wr(0x2c,0x2009);m.poll()
assert m.card.state=='receive' and not m.card.storage.overlay and not m.status_flags&0x800000
c.advance_wait(9999);m.poll();assert not m.card.storage.overlay
c.advance_wait(1);m.poll();assert m.card.state=='program' and m.card.storage.read(4,length)==payload and not m.status_flags&0x800000
assert ic.levels[130] and m.status_flags&0x500==0x500
cmd(0xc4d,0x10000);assert m.card.state=='program' and m.pending_busy['program_enable']
c.advance_wait(89999);m.poll();assert m.card.state=='program'
c.advance_wait(1);m.poll();assert m.card.state=='transfer' and m.status_flags&0x800000
assert m.card.media.open('rb').read()==b'\xcc'*Media.size
copy=pickle.loads(pickle.dumps(m.card.storage));assert copy.read(4,length)==payload and copy.record['dirty_bytes']==length
before=dict(copy.overlay)
for sector,data in ((Media.size//512-1,b'\x00'*1024),(0,b'x'*513),(0,b'x'*1049088)):
 try:copy.write(sector,data)
 except RuntimeError:pass
 else:raise AssertionError('Out-of-range/misaligned overlay write accepted')
 assert copy.overlay==before
# Read back the changed sectors through the opposite, real RAM-DMA direction.
wr(0x2c,0);wr(0x38,0x7ffffff);b.write(u,0x14,4,0x21,None);cmd(0x457,length//512)
u.mem_write(0x12000,descriptors(0x30000));wr(0x2c,0x200a)
for o,v in ((0,0x31),(0x14,4096),(0x1c,1),(0x24,512),(0x28,length)):m.dml.access(o,True,v)
m.dml.access(12,True,1);b.write(u,0x1058,4,doorbell,None);wr(0x2c,0x200b);cmd(0x1452,4);c.advance_wait(10000);m.poll()
assert bytes(u.mem_read(0x30000,length))==payload and m.card.state=='transfer'
assert e.record['bytes_read_from_ram']==length and e.record['bytes_written']==length
print(f'PASS:{length} byte consumer DMA->COW, no early completion, busy timing, immutable base, overlay persistence/bounds and producer DMA readback')
