"""VPE integer source/divider clock, clock-8960.c vpe_clk.
CC110 root2/branch0/retain31 and existing passive23:16; NS118 div15:12/src2:0;
haltA1c8 bit28. Existing PXO/PLL2/PLL8/ground parents and1us gate delay.
No VPE engine, camera frames or DMA completion.
"""
from mmcc_gfx3d_clock import Gfx3dClock
class VpeClock(Gfx3dClock):
 control_offset=0x110;status_offset=0x1c8;enable_mask=0x80000005
 def __init__(self,registers,clock,pll_bank,pll8):
  super().__init__(registers,clock,pll_bank,pll8)
  for off in (0x110,0x118):registers.setdefault(off,0)
  self.record['scope']=__doc__
 def owns(self,off):return off in (0x110,0x118)
 def decode(self,cc):
  ns=self.registers[0x118];source=ns&7;return (0,source,1,((ns>>12)&15)+1,self.source_hz(source))
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  masks={0x110:0x80ff0005,0x118:0xf007}
  if off not in masks or type(value) is not int or value<0 or value&~masks[off]:raise RuntimeError('Unsupported VPE clock field')
  if off==0x118:
   if self.registers[0x110]&5==5 and value!=self.registers[off]:raise RuntimeError('Active VPE divider/source reprogram')
   self.source_hz(value&7)
  else:self.validate_control(value)
  self.registers[off]=value;self.request(self.registers[0x110])
 def settle(self):
  sig=self.decode(self.registers[0x110]) if self.requested else None
  self.running=bool(sig and sig[4] and self.clock()>=self.deadline);self.pending=self.clock()<self.deadline;self.record['running']=self.running
  if sig:self.record.update(source=sig[1],nominal_hz=sig[4]//sig[3],rate_numerator=sig[4],rate_denominator=sig[3])
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):self.settle();return 0xffffffff^((1<<28) if self.running else 0)
