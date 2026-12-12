import sys
sys.path[:0]=['work','work/analysis-deps']
from qcom_sdcc_idle import SdccIdle
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
from gicv2_model import GicV2
t=[0];ic=GicV2(1);m=SdccIdle(lambda:t[0],ic);m.card=MmcIdentification(m.clock);m.card.state='transfer';m.card.ext_csd=make_ext_csd(15269888)
def wr(o,v):m.write(None,o,4,v,None)
wr(0,3);wr(4,0x9300);wr(0x3c,0x200500);wr(0x28,512);wr(0x2c,0x2003);wr(8,0xcccc0000);wr(12,0x1448)
assert not m.status_flags and not m.fifo.remaining()
t[0]+=10000;m.poll();assert m.fifo.remaining()==512 and m.read(None,0x44,4,None)==16 and ic.levels[136]
data=bytearray()
for n in range(128):
 assert not m.status_flags&0x500
 data.extend(m.read(None,0x80+(n%16)*4,4,None).to_bytes(4,'little'))
 assert m.read(None,0x30,4,None)==512-4*(n+1)
assert data==m.card.ext_csd and m.status_flags&0x500==0x500 and not m.fifo.remaining()
assert int.from_bytes(data[212:216],'little')==15269888
try:m.read(None,0x80,4,None)
except RuntimeError:pass
else:raise AssertionError('FIFO underrun accepted')
wr(0x38,0x7ffffff);assert not ic.levels[136]
wr(0x2c,0);assert m.fifo.payload is None
for control in (0x2001,0x200b,0x1003):
 try:wr(0x2c,control)
 except RuntimeError:pass
 else:raise AssertionError('unsupported write/DMA/geometry accepted')
print('PASS: timed EXT_CSD,16-word PIO FIFO, exact512-byte payload, data count, last-read-only completion, masked IRQ, underrun and DMA/write guards')
