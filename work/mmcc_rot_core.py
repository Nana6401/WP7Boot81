"""Banked ROT integer source/divider; no rotator engine or DMA completion.

clock-8960.c: CC0xe0 bits2/0, NS0xe8 bank30, source18:16/21:19,
divider25:22/29:26. Halt vectorC bit15.1us synthetic gate/bank latency.
"""
from mmcc_gfx3d_clock import Gfx3dClock
class RotCoreClock(Gfx3dClock):
 control_offset=0xe0
 status_offset=0x1d0
 enable_mask=5
 def __init__(self,registers,clock,pll_bank,pll8=None):
  super().__init__(registers,clock,pll_bank,pll8);self.record['scope']=__doc__
 def decode_ns(self,ns):
  bank=(ns>>30)&1;src=(ns>>(19 if bank else 16))&7;div=((ns>>(26 if bank else 22))&15)+1
  return (bank,src,1,div,self.source_hz(src))
 def decode(self,cc):return self.decode_ns(self.registers[0xe8])
 def configure(self,offset,value):
  if offset!=0xe8 or value&~0x7fff0000:raise RuntimeError('Unsupported ROT source/divider fields')
  ns=self.registers[0xe8];bank=(ns>>30)&1;mask=(0x3c380000 if bank else 0x03c70000)
  if self.registers[0xe0]&5==5 and not (ns^value)&0x40000000 and (ns^value)&mask:raise RuntimeError('ROT active divider bank cannot be changed')
  self.decode_ns(value)
 def status(self):self.settle();return 0xffffffff^((1<<15) if self.running else 0)
 def settle(self):
  sig=self.decode(self.registers[0xe0]) if self.requested else None
  self.running=bool(self.requested and sig[4] and self.clock()>=self.deadline);self.pending=self.clock()<self.deadline
  self.record['running']=self.running
  if sig:self.record.update(active_bank=sig[0],source=sig[1],divider=sig[3],rate_numerator=sig[4],rate_denominator=sig[3],nominal_hz=sig[4]//sig[3])
