import sys
sys.path[:0]=['work','work/analysis-deps']
from gcc_usb_hs1_clock import UsbHs1Clock
from instruction_clock import InstructionClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();r={};p=Pll();m=UsbHs1Clock(r,c.now,p)
m.write(0x290c,0x80);m.write(0x2908,0x500df);m.write(0x290c,0xe40b43)
c.advance_wait(999);assert m.halt_bits_clear()==0;c.advance_wait(1);assert m.halt_bits_clear()==1 and m.record['nominal_hz']==60000000
p.ready=False;assert m.halt_bits_clear()==0;p.ready=True;assert m.halt_bits_clear()==1
before=dict(r)
for off,value in ((0x2908,0x400df),(0x290c,0xe40b44),(0x290c,0xffffffff)):
 try:m.write(off,value)
 except RuntimeError:pass
 else:raise AssertionError('USB active/unknown clock programming accepted')
 assert r==before
m.write(0x290c,0xe40143);c.advance_wait(1000);assert m.halt_bits_clear()==0
print('PASS: USB60MHz fractional root, timed gate/halt, parent loss, disable and active/unknown-field guards')
