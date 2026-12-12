"""Bounded USB HS1 PORTSC interface configuration, not a transfer backend.

LK msm8960 iomap/hsusb.h: base12500000, PORTSC184. The observed ULPI
selection80000000 is latched. Connection/speed/PHY-ready inputs are not
fabricated; active operations and unlisted registers stop explicitly.
"""
BASE=0x12500000
class UsbConfig:
 def __init__(self,clock=None,clock_backend=None):
  self.portsc=0;self.phy_ctrl=0;self.usbcmd=0;self.clock=clock;self.clock_backend=clock_backend;self.reset_deadline=None
  self.record=dict(scope=__doc__,portsc=0,phy_ctrl=0,accesses=[],core_reset_completions=0)
 def access(self,offset,size,write=False,value=0):
  if offset==0x170 and getattr(self,'ulpi',None) is not None:return self.ulpi.access(size,write,value)
  if offset==0x140 and size==4:
   if self.reset_deadline is not None and self.clock()>=self.reset_deadline and self.clock_backend.halt_bits_clear():
    self.usbcmd=0;self.reset_deadline=None;self.record['core_reset_completions']+=1
   if write:
    if value not in (0,2) or self.reset_deadline is not None:raise RuntimeError('USB run/active/reset-reprogram operation requires a controller backend')
    if value==2:
     if self.clock is None or self.clock_backend is None:raise RuntimeError('USB reset requires a timed source-clock backend')
     self.reset_deadline=self.clock()+10000
    self.usbcmd=value
   self.record['accesses'].append(dict(offset=hex(offset),write=write,value=self.usbcmd))
   if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
   return self.usbcmd
  if offset==0x240 and size==4 and (not write or type(value) is int and 0<=value<=3):
   # msm_hsusb_hw.h PHY_POR_ASSERT bit0 / PHY_RETEN bit1. These
   # are level/configuration latches, never a PHY-ready indication.
   if write:self.phy_ctrl=value;self.record['phy_ctrl']=value
   self.record['accesses'].append(dict(offset=hex(offset),write=write,value=self.phy_ctrl))
   if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
   return self.phy_ctrl
  if offset!=0x184 or size!=4 or write and value not in (0,0x80000000):raise RuntimeError('Unsupported USB HS1 register/configuration '+hex(offset)+' value '+hex(value))
  if write:self.portsc=value;self.record['portsc']=value
  self.record['accesses'].append(dict(offset=hex(offset),write=write,value=self.portsc))
  if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
  return self.portsc
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
