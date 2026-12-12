"""Banked8-bit VCODEC clock: clock-8960.c bmnd_info_vcodec.
CCf8 bank13/root2/branch0; MD0fc/MD1128, M15:8/~N7:0.
NS100 bank0 N18:11/src2:0/reset31, bank1 N26:19/src29:27/reset30.
CC bank0 MND5/mode7:6; bank1 MND10/mode12:11; haltC1d0 bit29.
Existing source availability and1us gate/bank delay; no video engine or DMA.
"""
from mmcc_gfx3d_clock import Gfx3dClock
class VcodecClock(Gfx3dClock):
 control_offset=0xf8;status_offset=0x1d0;enable_mask=0xc0ff3ce5
 def __init__(self,registers,clock,pll_bank,pll8):
  super().__init__(registers,clock,pll_bank,pll8)
  for off in (0xf8,0xfc,0x128,0x100):registers.setdefault(off,0)
  self.record['scope']=__doc__
 def owns(self,off):return off in (0xf8,0xfc,0x128,0x100)
 def decode(self,cc):
  bank=(cc>>13)&1;ns=self.registers[0x100];md=self.registers[0x128 if bank else 0xfc];source=(ns>>(27 if bank else 0))&7;hz=self.source_hz(source)
  if ns&(1<<(30 if bank else 31)):return (bank,source,1,1,0)
  m=1;n=1
  if cc&(1<<(10 if bank else 5)):
   m=(md>>8)&255;n=m+(~(ns>>(19 if bank else 11))&255)
   if (cc>>(11 if bank else 6))&3!=2 or not 0<m<n<=255 or (~md)&255!=n:raise RuntimeError('Invalid VCODEC M/N configuration')
  return (bank,source,m,n,hz)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  masks={0xf8:0xc0ff3ce5,0xfc:0xffff,0x128:0xffff,0x100:0xfffff807}
  if off not in masks or type(value) is not int or value<0 or value&~masks[off]:raise RuntimeError('Unsupported VCODEC clock field')
  cc=self.registers[0xf8];bank=(cc>>13)&1;active=cc&5==5
  if off in (0xfc,0x128) and active and off==(0x128 if bank else 0xfc) and value!=self.registers[off]:raise RuntimeError('Active VCODEC MD reprogram')
  if off==0x100:
   active_mask=(0xff<<(19 if bank else 11))|(7<<(27 if bank else 0))|(1<<(30 if bank else 31))
   if active and (value^self.registers[off])&active_mask:raise RuntimeError('Active VCODEC NS reprogram')
   self.source_hz((value>>(27 if bank else 0))&7)
  if off==0xf8:
   if active and value&5==5 and (value>>13)&1==bank and (cc^value)&(0x1c00 if bank else 0xe0):raise RuntimeError('Active VCODEC MND reprogram')
   self.validate_control(value)
  self.registers[off]=value;self.request(self.registers[0xf8])
 def settle(self):
  sig=self.decode(self.registers[0xf8]) if self.requested else None
  ready=bool(sig and sig[4])
  self.running=self.requested and ready and self.clock()>=self.deadline
  self.pending=self.clock()<self.deadline
  self.record['running']=self.running
  if sig:self.record.update(active_bank=sig[0],source=sig[1],rate_numerator=sig[4]*sig[2],rate_denominator=sig[3],nominal_hz=sig[4]*sig[2]//sig[3])
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):self.settle();return 0xffffffff^((1<<29) if self.running else 0)
