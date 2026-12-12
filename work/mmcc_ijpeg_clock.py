"""IJPEG single-bank8-bit M/N clock, clock-8960.c ijpeg_clk.
CC98 branch0/root2/MND5/mode7:6/retain31; MD9c M15:8/~N7:0;
NSa0 ~N-M23:16/div15:12/src2:0 and MND reset7; haltA1c8 bit24.
Existing PXO/PLL2/PLL8/ground source availability;1us virtual gate delay.
No JPEG encoding, decoding, DMA or engine completion.
"""
from mmcc_gfx3d_clock import Gfx3dClock
class IjpegClock(Gfx3dClock):
 control_offset=0x98;status_offset=0x1c8;enable_mask=0x800000e5
 def __init__(self,registers,clock,pll_bank,pll8):
  super().__init__(registers,clock,pll_bank,pll8)
  for off in (0x98,0x9c,0xa0):registers.setdefault(off,0)
  self.record['scope']=__doc__
 def owns(self,off):return off in (0x98,0x9c,0xa0)
 def decode(self,cc):
  ns=self.registers[0xa0];md=self.registers[0x9c];source=ns&7;hz=self.source_hz(source);div=((ns>>12)&15)+1
  if ns&0x80:return (0,source,1,1,0)
  m=1;n=1
  if cc&0x20:
   m=(md>>8)&255;n=m+(~(ns>>16)&255)
   if (cc>>6)&3!=2 or not 0<m<n<=255 or (~md)&255!=n:raise RuntimeError('Invalid IJPEG M/N encoding')
  return (0,source,m,div*n,hz)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  raw=value
  if off==0xa0 and type(value) is int:
   if value&0xf00 not in (0,0x700,0xf00):raise RuntimeError('Unsupported IJPEG NS padding')
   value&=~0xf00 # Explicit virtual write-ignore of unused NS11:8 zero, donor0x700 or all-one padding.
  masks={0x98:0x80ff00e5,0x9c:0xffff,0xa0:0xfff087}
  if off not in masks or type(value) is not int or value<0 or value&~masks[off]:raise RuntimeError('Unsupported IJPEG clock field')
  cc=self.registers[0x98];active=cc&5==5
  if active and (off in (0x9c,0xa0) and value!=self.registers[off] or off==0x98 and value&5==5 and (cc^value)&0xe0):raise RuntimeError('IJPEG source/MND changes while active')
  if off==0x98:self.validate_control(value)
  if off==0xa0:self.source_hz(value&7)
  self.registers[off]=value;self.request(self.registers[0x98])
  if raw!=value:
   rows=self.record.setdefault('padding_normalizations',[]);rows.append(dict(offset=off,raw=raw,effective=value));del rows[:-64]
 def settle(self):
  sig=self.decode(self.registers[0x98]) if self.requested else None
  self.running=bool(self.requested and sig[4] and self.clock()>=self.deadline);self.pending=self.clock()<self.deadline;self.record['running']=self.running
  if sig:self.record.update(source=sig[1],rate_numerator=sig[4]*sig[2],rate_denominator=sig[3],nominal_hz=sig[4]*sig[2]//sig[3])
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):self.settle();return 0xffffffff^((1<<24) if self.running else 0)
