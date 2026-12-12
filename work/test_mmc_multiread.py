import sys,io,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from instruction_clock import InstructionClock
from gicv2_model import GicV2
from qcom_sdcc_idle import SdccIdle
from qcom_bam_control import BamControl
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
from sdcc_bam_read import BamRead
length=int(sys.argv[1]) if len(sys.argv)>1 else 8192
class Media:
 size=2097152;info={'read_only':True}
 def open(self,mode):assert mode=='rb';return io.BytesIO(bytes(range(256))*(self.size//256))
c=InstructionClock();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x200000);u._native_restartable_ram_ranges=((0x10000,0x210000),);ic=GicV2(1);m=SdccIdle(c.now,ic);b=BamControl()
m.card=MmcIdentification(c.now);m.card.state='transfer';m.card.ext_csd=make_ext_csd(64);m.card.media=Media();m.card.rca=1
g=dict(u=u,instruction_clock=c,gic_model=ic);e=BamRead(g,b,m);m.dma_backend=e;m.dml.backend=e;b.dma_backend=e
b.state.update(ctrl=2,irq_mask=2);b.pipes[1].update(ctrl=0x2a,irq_enable=0x21);b.fifos[1].update(desc_addr=0x11000,desc_bytes=4096)
parts=[(0x20000+n,min(4096,length-n)) for n in range(0,length,4096)]
u.mem_write(0x11000,b''.join(struct.pack('<IHH',a,n,0xc000 if i==len(parts)-1 else 0x8000) for i,(a,n) in enumerate(parts)))
def wr(o,v):m.write(u,o,4,v,None)
def cmd(word,arg):
 wr(0x38,0x7ffffff);wr(8,arg);wr(12,word);c.advance_wait(10000);m.poll()
wr(0,3);wr(4,0x9300);wr(0x3c,0x8007ff)
for auto in (False,True):
 if auto:cmd(0x457,length//512)
 wr(0x28,length);wr(0x2c,0x200a)
 for o,v in ((0,0x31),(0x14,4096),(0x1c,1),(0x24,512),(0x28,length)):m.dml.access(o,True,v)
 m.dml.access(12,True,1);b.fifos[1]['consumer']=0;b.write(u,0x1058,4,8*len(parts),None);wr(0x2c,0x200b)
 cmd(0x1452,2);assert m.card.state=='data' and m.read(u,0x30,4,None)==length
 c.advance_wait(10000);m.poll();assert m.read(u,0x30,4,None)==0
 assert bytes(u.mem_read(0x20000,length))==bytes(range(256))*(length//256)
 assert m.card.state==('transfer' if auto else 'data')
 if not auto:
  cmd(0x2c4c,0);assert m.card.state=='program';c.advance_wait(100000);m.poll();assert m.card.state=='transfer' and m.status_flags&0x800000
 wr(0x2c,0);b.write(u,0x94,4,0x21,None)
assert e.record['bytes_written']==2*length
for invalid,arg in ((513,0),(1049088,0),(8192,4094)):
 try:m.card.prepare(18,arg,invalid)
 except RuntimeError:pass
 else:raise AssertionError('Invalid multi-block read accepted')
print(f'PASS:{length} byte multi-descriptor DMA, exact media bytes, pending data count, CMD18/CMD12 stop state, CMD23 auto-stop, size/media bounds')
