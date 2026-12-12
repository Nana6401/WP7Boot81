"""Timed virtual VDD_JPEG GFS switch, common GFS control1a0/status1a4 bit8.
Enable8, retention9, clamp5 and low policy fields follow the common donor
power sequence. Available upstream rail and2us ramp are explicit virtual inputs;
switch status never asserts JPEG engine, DMA or operation completion.
"""
from mmcc_mdp_power import MdpPower
class IjpegPower(MdpPower):
 control_offset=0x1a0
 def __init__(self,registers,clock):
  registers.setdefault(self.control_offset,0);super().__init__(registers,clock);self.record['scope']=__doc__
 def read(self):self.settle();return self.registers[self.control_offset]
 def write(self,value):
  if type(value) is not int or value<0 or value&~self.control_mask:raise RuntimeError('Unsupported IJPEG GFS power control')
  self.registers[self.control_offset]=value;self.request(value)
