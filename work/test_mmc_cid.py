import sys
sys.path.insert(0,'work/analysis-deps')
from virtual_mmc_identification import MmcIdentification,crc7
from qcom_sdcc_idle import SdccIdle
assert crc7(bytes.fromhex('4000000000'))==0x4a
t=[1000001];m=SdccIdle(lambda:t[0]);card=MmcIdentification(m.clock,0);m.card=card;m.responses=[0]*4;m.response_command=0
for o,v in ((0,3),(4,0x9300),(0x3c,0x8003ff)):m.write(None,o,4,v,None)
def cmd(word,arg):
 m.write(None,0x38,4,0x7ffffff,None);m.write(None,8,4,arg,None);m.write(None,12,4,word,None);t[0]+=10000;m.poll();return m.responses[:]
assert cmd(0x441,0x40ff8000)[0]==0xc0ff8000 and card.state=='ready'
cid=cmd(0x4c2,0);assert card.state=='ident' and cid==card.cid
data=b''.join(x.to_bytes(4,'big') for x in cid);assert data[3:9]==b'WPBOOT' and data[-1]==crc7(data[:-1])*2+1
assert cmd(0x443,0x10000)[0]==0x700 and card.rca==1 and card.state=='standby'
csd=cmd(0x4c9,0x10000);assert csd==card.csd and card.state=='standby'
data=b''.join(x.to_bytes(4,'big') for x in csd);assert data[-1]==crc7(data[:-1])*2+1
assert cmd(0xc47,0x10000)[0]==0x900 and card.state=='transfer'
t[0]+=100000;m.poll()
assert cmd(0x44d,0x10000)[0]==0x900
for word,arg in ((0x449,0x10000),(0x4c9,0x20000),(0x448,0),(0x451,0)):
 before=(dict(m.regs),card.state,card.rca)
 try:m.write(None,8,4,arg,None);m.write(None,12,4,word,None)
 except RuntimeError:pass
 else:raise AssertionError('Invalid state/address/length/data accepted')
 assert (card.state,card.rca)==before[1:]
assert cmd(0x407,0) is not None and card.state=='standby' and m.status_flags==0x80
print('PASS: CRC7 vector, synthetic CID/product, R2 ordering, ready/ident/standby/transfer transitions, RCA, status, invalid response-length/state/data guards')
