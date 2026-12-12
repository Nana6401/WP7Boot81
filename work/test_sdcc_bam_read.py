import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from gicv2_model import GicV2
from qcom_bam_control import BamControl,BASE
from qcom_sdcc_idle import SdccIdle
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
from sdcc_bam_read import BamRead
pipe=int(sys.argv[1]) if len(sys.argv)>1 else 0
assert pipe in (0,1)
c=InstructionClock();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x30000);u._native_restartable_ram_ranges=((0x10000,0x40000),)
ic=GicV2(1);b=BamControl();m=SdccIdle(c.now,ic);m.card=MmcIdentification(c.now);m.card.state='transfer';m.card.ext_csd=make_ext_csd(15155200)
g=dict(u=u,instruction_clock=c,gic_model=ic);engine=BamRead(g,b,m);m.dma_backend=engine;m.dml.backend=engine;b.dma_backend=engine
b.state.update(ctrl=2,irq_mask=1<<pipe);b.pipes[pipe].update(ctrl=0x2a,irq_enable=0x21);b.fifos[pipe].update(desc_addr=0x11000,desc_bytes=4096)
u.mmio_map(BASE,8192,b.read,None,b.write,None);u.mem_write(0x10000,bytes.fromhex('01607047'))
def doorbell(value):
 before_count=b.record.get('access_count',len(b.record['accesses']))
 u.reg_write(UC_ARM_REG_R0,BASE+0x1018+0x40*pipe);u.reg_write(UC_ARM_REG_R1,value);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2)
 assert b.record['access_count']==before_count+1
def wr(o,v):m.write(u,o,4,v,None)
def stage():
 for o,v in ((0,0x31),(0x14,4096),(0x24,512),(0x28,512)):m.dml.access(o,True,v)
 m.dml.access(0x1c,True,pipe);m.dml.access(12,True,1)
def command():
 for o,v in ((0,3),(4,0x9300),(0x3c,0x8007ff),(0x28,512),(0x2c,0x200b),(8,0),(12,0x1448)):wr(o,v)
u.mem_write(0x11000,struct.pack('<IHH',0x20000,512,0xc000));u.mem_write(0x20000,b'\xcc'*512)
stage();assert m.dml.access(4)==0x10000 and b.read(u,0x1018+0x40*pipe,4,None)==0;doorbell(8);assert b.read(u,0x1018+0x40*pipe,4,None)==8;command()
c.advance_wait(9999);m.poll();assert bytes(u.mem_read(0x20000,512))==b'\xcc'*512
c.advance_wait(1);m.poll();assert engine.payload and engine.deadline==20000 and not b.pipes[pipe]['irq_status']
c.advance_wait(9999);m.poll();assert bytes(u.mem_read(0x20000,512))==b'\xcc'*512
c.advance_wait(1);m.poll();assert bytes(u.mem_read(0x20000,512))==bytes(m.card.ext_csd)
assert b.fifos[pipe]['consumer']==8 and b.pipes[pipe]['irq_status']==0x21 and ic.levels[130] and ic.levels[136]
assert b.read(u,0xf8c,4,None)==1<<pipe and m.dml.access(4)==0x10001
b.write(u,0x14+0x80*pipe,4,0x21,None);assert not ic.levels[130]
wr(0x2c,0);wr(0x38,0x7ffffff)
# Invalid second descriptor must reject the batch without a partial data write.
stage();b.fifos[pipe]['consumer']=0
for address,flags in ((0x12400000,0xc000),(0x30000,0x800),(0xffffffff,0xc000)):
 u.mem_write(0x11000,struct.pack('<IHH',0x20000,256,0x8000)+struct.pack('<IHH',address,256,flags))
 before=bytes(u.mem_read(0x20000,512))
 try:doorbell(16)
 except RuntimeError:pass
 else:raise AssertionError('Invalid DMA descriptor accepted')
 assert engine.queue is None and bytes(u.mem_read(0x20000,512))==before
# A two-descriptor ring wrap transfers each payload half to the given RAM span.
u.mem_write(0x11ff8,struct.pack('<IHH',0x22000,256,0x8000));u.mem_write(0x11000,struct.pack('<IHH',0x23000,256,0xc000));b.fifos[pipe]['consumer']=4088
doorbell(8);command();c.advance_wait(10000);m.poll();c.advance_wait(10000);m.poll()
assert bytes(u.mem_read(0x22000,256))+bytes(u.mem_read(0x23000,256))==bytes(m.card.ext_csd)
assert engine.record['bytes_written']==1024 and engine.record['descriptor_count']==3
print('PASS: native BAM doorbell, validated read DMA, exact data and timing, DML busy/idle, IRQ130/136, W1C, ring wrap, atomic bad-destination/flags rejection')
