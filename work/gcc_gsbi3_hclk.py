"""GSBI3 HCLK enable4/HWCG6 at2a00, halt CFPB-A2fcc bit3.

clock-8960.c gsbi3_p_clk. Shared available virtual bus parent and1us gate
latency are assumptions; no UART/I2C/SPI controller or transfer is modeled.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class Gsbi3Hclk(RotAhbClock):
 control_offset=0x2a00;status_offset=0x2fcc;enable_mask=0x10;halt_mask=8
 allowed_mask=0x50
 def __init__(self,registers,clock):
  self.registers=registers;super().__init__(clock);self.record['scope']=__doc__
 def owns(self,off):return off in (self.control_offset,self.status_offset)
 def read(self,off):
  if off==self.status_offset:return self.status()
  if off==self.control_offset:return self.registers[off]
  raise RuntimeError('Unknown GSBI3 HCLK read')
 def write(self,off,value):
  if off!=self.control_offset or value&~self.allowed_mask:raise RuntimeError('Unsupported bus HCLK configuration/status write')
  self.registers[off]=value;self.request(bool(value&self.enable_mask))

class GsbiHclkBank:
 """Finite GSBI1..12 HCLK profiles from clock-8960.c, with shared virtual
 parent assumptions. Only bus gates/HWCG and individual halt bits are modeled.
 """
 PROFILES={1:(0x2fcc,11),2:(0x2fcc,7),3:(0x2fcc,3),4:(0x2fd0,27),5:(0x2fd0,23),6:(0x2fd0,19),7:(0x2fd0,15),8:(0x2fd0,11),9:(0x2fd0,7),10:(0x2fd0,3),11:(0x2fd4,18),12:(0x2fd4,14)}
 def __init__(self,registers,clock,existing3=None):
  self.branches={}
  for index,(status,bit) in self.PROFILES.items():
   branch=existing3 if index==3 and existing3 is not None else Gsbi3Hclk(registers,clock)
   if branch is not existing3:
    branch.control_offset=0x29c0+0x20*(index-1);branch.status_offset=status;branch.halt_mask=1<<bit
   branch.record.update(channel=index,scope=self.__doc__);self.branches[index]=branch
  self.record=dict(scope=self.__doc__,branches={i:b.record for i,b in self.branches.items()})
  self.add_ce1()
 def add_ce1(self):
  reference=self.branches[3]
  for index,off,bit,mask,name in ((13,0x2720,1,0x10,'CE1 bus'),(14,0x2724,27,0x50,'CE1 core')):
   if index in self.branches:raise ValueError('CE1 gate already modeled')
   reference.registers.setdefault(off,0)
   branch=Gsbi3Hclk(reference.registers,reference.clock);branch.control_offset=off;branch.status_offset=0x2fd4;branch.halt_mask=1<<bit;branch.allowed_mask=mask
   branch.record.update(scope='clock-8960.c CE1 bus/core gate only; available virtual parent and1us delay; no crypto engine or operation completion',profile=name)
   self.branches[index]=branch;self.record['branches'][index]=branch.record
 def owns(self,off):return off in (0x2fcc,0x2fd0,0x2fd4) or any(off==b.control_offset for b in self.branches.values())
 def read(self,off):
  if off in (0x2fcc,0x2fd0,0x2fd4):
   result=0xffffffff
   for branch in self.branches.values():
    if branch.status_offset==off:result&=branch.status()
   return result
  return next(b for b in self.branches.values() if b.control_offset==off).read(off)
 def write(self,off,value):
  branch=next((b for b in self.branches.values() if b.control_offset==off),None)
  if branch is None:raise RuntimeError('GSBI halt-status write rejected')
  return branch.write(off,value)
