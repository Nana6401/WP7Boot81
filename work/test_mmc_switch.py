import sys
sys.path[:0]=['work','work/analysis-deps']
from qcom_sdcc_idle import SdccIdle
from virtual_mmc_identification import MmcIdentification
from mmc_extcsd_control import make_ext_csd
from gicv2_model import GicV2
t=[0];ic=GicV2(1);m=SdccIdle(lambda:t[0],ic);m.card=MmcIdentification(m.clock);m.card.state='transfer';m.card.rca=1;m.card.ext_csd=make_ext_csd(15155200)
def wr(o,v):m.write(None,o,4,v,None)
wr(0,3);wr(4,0x9300);wr(0x3c,0x800040);wr(8,0x03b70100);wr(12,0xc46)
assert m.card.ext_csd[183]==0 and m.card.state=='transfer'
t[0]=10000;m.poll();assert m.card.state=='program' and m.card.ext_csd[183]==0 and m.status_flags==0x40 and ic.levels[136]
wr(0x38,0x40);assert not ic.levels[136]
t[0]=109999;m.poll();assert m.card.state=='program' and m.card.ext_csd[183]==0 and not m.status_flags
t[0]=110000;m.poll();assert m.card.state=='transfer' and m.card.ext_csd[183]==1 and m.status_flags==0x800000 and ic.levels[136]
wr(0x38,0x800000);assert not ic.levels[136]
wr(8,0x10000);wr(12,0xc4d);t[0]+=10000;m.poll();assert m.card.state=='transfer' and m.pending_busy is None and m.status_flags==0x800040
wr(0x38,0x800040)
for argument in (0x03b70300,0x03b90200,0x03b30100,0x02b70100,0x03b70101):
 before=bytes(m.card.ext_csd)
 try:wr(8,argument);wr(12,0xc46)
 except RuntimeError:pass
 else:raise AssertionError('Unsupported SWITCH accepted')
 assert bytes(m.card.ext_csd)==before
print('PASS: MMC SWITCH response and busy timing boundaries, deferred bus-width commit, normal mask/W1C IRQ136, unsupported fields and values rejected')
