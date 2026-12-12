"""VFE single-bank8-bit M/N camera clock, clock-8960.c vfe_clk.
CC104 root2/branch0/MND5/mode7:6/CSI-VFE12; MD108 M15:8/~N7:0;
NS10c ~N-M23:16/div11:10/src2:0 and MND reset7; haltB1cc bits6/8.
Existing source availability and1us virtual gate delay. No camera frames,
sensor/CSI transactions, DMA or operation completion. Zero/all-one padding
in unused NS15:12/9:8 is an explicit virtual write-ignore convention.
"""
from mmcc_gfx3d_clock import Gfx3dClock
class VfeClock(Gfx3dClock):
 control_offset=0x104;status_offset=0x1cc;enable_mask=0x10e5
 def __init__(self,registers,clock,pll_bank,pll8):
  super().__init__(registers,clock,pll_bank,pll8)
  for off in (0x104,0x108,0x10c):registers.setdefault(off,0)
  self.record['scope']=__doc__;self.csi_deadline=clock()
 def owns(self,off):return off in (0x104,0x108,0x10c)
 def decode(self,cc):
  ns=self.registers[0x10c];md=self.registers[0x108];source=ns&7;hz=self.source_hz(source);div=((ns>>10)&3)+1
  if ns&0x80:return (0,source,1,1,0)
  m=1;n=1
  if cc&0x20:
   m=(md>>8)&255;n=m+(~(ns>>16)&255)
   if (cc>>6)&3!=2 or not 0<m<n<=255 or (~md)&255!=n:raise RuntimeError('Invalid VFE M/N encoding')
  return (0,source,m,div*n,hz)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  raw=value
  if off==0x10c and type(value) is int:
   if value&0xf300 not in (0,0xf300):raise RuntimeError('Unsupported VFE NS padding')
   value&=~0xf300 # Explicit virtual write-ignore of unused unused NS15:12/9:8 zero/all-one padding.
  masks={0x104:0x00ff10e5,0x108:0xffff,0x10c:0xff0c87}
  if off not in masks or type(value) is not int or value<0 or value&~masks[off]:raise RuntimeError('Unsupported VFE clock field')
  cc=self.registers[0x104];active=cc&5==5
  if active and (off in (0x108,0x10c) and value!=self.registers[off] or off==0x104 and value&5==5 and (cc^value)&0xe0):raise RuntimeError('VFE source/MND changes while active')
  if off==0x104:self.validate_control(value)
  if off==0x10c:self.source_hz(value&7)
  self.registers[off]=value;self.request(self.registers[0x104])
  if off==0x104 and (cc^value)&0x1000:self.csi_deadline=self.clock()+1000
  if raw!=value:
   rows=self.record.setdefault('padding_normalizations',[]);rows.append(dict(offset=off,raw=raw,effective=value));del rows[:-64]
 def settle(self):
  sig=self.decode(self.registers[0x104]) if self.requested else None
  self.running=bool(self.requested and sig[4] and self.clock()>=self.deadline);self.pending=self.clock()<self.deadline;self.record['running']=self.running
  if sig:self.record.update(source=sig[1],rate_numerator=sig[4]*sig[2],rate_denominator=sig[3],nominal_hz=sig[4]*sig[2]//sig[3])
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):
  self.settle();csi=bool(self.registers[0x104]&0x1000 and self.running and self.clock()>=self.csi_deadline);self.record['csi_running']=csi
  return 0xffffffff^(((1<<6) if self.running else 0)|((1<<8) if csi else 0))
