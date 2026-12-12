import sys
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from lcc_slimbus_clock import SlimbusClock
class Parent:
 ready=True
 def hz(self):return 393216000 if self.ready else 0
c=InstructionClock();r={0xcc:0xfc00015a,0xd0:0x1fb};p=Parent();s=SlimbusClock(r,c.now,p)
s.write(0xcc,0xfc00035a);assert s.status()==0 and s.record['nominal_root_hz']==24576000
s.write(0xcc,0xfc00075a);c.advance_wait(999);assert s.status()==0;c.advance_wait(1);assert s.status()==1
s.write(0xcc,0xfc00175a);c.advance_wait(999);assert s.status()==1;c.advance_wait(1);assert s.status()==3
p.ready=False;assert s.status()==0;p.ready=True;assert s.status()==3
before=dict(r)
for off,value in ((0xd0,0x1fa),(0xcc,0xfc00175b),(0xd4,0),(0xcc,0xffffffff)):
 try:s.write(off,value)
 except RuntimeError:pass
 else:raise AssertionError('SLIMbus active reprogramming/status/unknown field accepted')
 assert r==before
s.write(0xcc,0xfc00015a);assert s.status()==0
s.write(0xd0,0);s.write(0xcc,0x600);c.advance_wait(1000);assert s.status()==1 and s.record['nominal_root_hz']==27000000
print('PASS: SLIMbus24.576MHz M/N and27MHz PXO roots, delayed audio/SPS gates, parent loss, disable, active-write/status/unknown-field guards')
