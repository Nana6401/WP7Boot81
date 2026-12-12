import sys
sys.path.insert(0,'work/analysis-deps')
from qcom_sdcc_idle import SdccIdle
from virtual_mmc_identification import MmcIdentification
from gicv2_model import GicV2
t=[0];m=SdccIdle(lambda:t[0],GicV2(1));m.card=MmcIdentification(m.clock);m.responses=[0]*4;m.response_command=0
def wr(o,v):m.write(None,o,4,v,None)
wr(0,3);wr(4,0x9300);wr(0x3c,0x8003ff)
for cmd in (5,8,55):
 wr(8,0x1aa if cmd==8 else 0);wr(12,0x440|cmd);start=t[0]
 assert m.pending_command and not m.status_flags
 t[0]=start+159999;m.poll();assert not m.status_flags
 t[0]+=1;m.poll();assert m.status_flags==4 and m.card.state=='idle' and m.response_command==0
 wr(0x38,4)
wr(8,0x40ff8000);wr(12,0x441);t[0]+=10000;m.poll();assert m.status_flags==0x40 and m.responses[0]==0x40ff8000 and m.card.state=='idle'
wr(0x38,0x40);t[0]=1000000;wr(12,0x441);t[0]+=10000;m.poll()
assert m.card.state=='ready' and m.responses[0]==0xc0ff8000 and m.read(None,0x10,4,None)==1
wr(0x38,0x40)
for command in (0x442,0x445,0x448):
 before=(dict(m.regs),m.card.state,m.pending_command)
 try:wr(12,command)
 except RuntimeError:pass
 else:raise AssertionError('Unsupported identification/data accepted')
 assert before==(dict(m.regs),m.card.state,m.pending_command)
wr(12,0x400);t[0]+=10000;m.poll();assert m.card.state=='idle' and m.card.ready_at==t[0]+1000000
print('PASS: SD probes time out in MMC idle; timed OCR power-up, native status/response registers, state transitions and unsupported command guards')
