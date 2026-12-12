"""Virtual GFX3D GFS control0x188; donor predicate0x26ef8 uses status1a4 bit5.
Common GFS enable8/clamp5/retention9, available virtual rail and2us ramp.
Power switch only: no camera/CSI/DMA or frame-completion state.
"""
from mmcc_mdp_power import MdpPower
class Gfx3dPower(MdpPower):
 control_offset=0x188
 def __init__(self,registers,clock):
  registers.setdefault(self.control_offset,0);super().__init__(registers,clock);self.record['scope']=__doc__
 def read(self):self.settle();return self.registers[self.control_offset]
 def write(self,value):
  if type(value) is not int or value<0 or value&~self.control_mask:raise RuntimeError('Unsupported GFX3D GFS power control')
  self.registers[self.control_offset]=value;self.request(value)
