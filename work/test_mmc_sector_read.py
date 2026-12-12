import sys,io
sys.path[:0]=['work','work/analysis-deps']
from qcom_sdcc_idle import SdccIdle
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
class Media:
 size=4096;info={'read_only':True}
 def open(self,mode):
  assert mode=='rb';return io.BytesIO(bytes(range(256))*16)
t=[0];m=SdccIdle(lambda:t[0]);c=MmcIdentification(m.clock);c.state='transfer';c.media=Media();c.ext_csd=make_ext_csd(8);m.card=c
def wr(o,v):m.write(None,o,4,v,None)
wr(0,3);wr(4,0x9300);wr(8,512);wr(12,0x450);t[0]+=10000;m.poll();assert m.status_flags==0x40
wr(0x38,0x7ffffff);wr(0x28,512);wr(0x2c,0x2003);wr(8,3);wr(12,0x1451);t[0]+=10000;m.poll()
assert c.state=='data' and m.fifo.remaining()==512
data=b''.join(m.read(None,0x80,4,None).to_bytes(4,'little') for _ in range(128))
assert data==bytes(range(256))*2 and c.state=='transfer' and m.status_flags&0x500==0x500
wr(0x2c,0);wr(0x2c,0x2003)
for word,arg in ((0x1451,8),(0x1458,0),(0x450,1024)):
 before=(c.state,m.pending_command)
 try:wr(8,arg);wr(12,word)
 except RuntimeError:pass
 else:raise AssertionError('Out-of-range/write/invalid block length accepted')
 assert before==(c.state,m.pending_command)
print('PASS: CMD16, exact backing-sector bytes via CMD17/PIO, data-state completion, immutable bounds and unsupported write guards')
