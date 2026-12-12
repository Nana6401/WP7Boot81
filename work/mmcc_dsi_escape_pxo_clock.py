"""Virtual Donor DSI1 escape root/branch gate in an explicit PXO-only virtual scenario.

Original donor descriptor/programmer defines CC0xcc root bit2/branch bit0 and halt0x1e8 bit1.
Only PXO source0 and dividers1..16 (NS0x11c bits15:12) are supported. Parent
availability and1us gate latency are explicit virtual inputs, not measurements.
"""
class DsiEscapePxoClock:
 control_offset=0xcc
 status_offset=0x1e8
 enable_mask=5
 def __init__(self,registers,clock,parent_available=True):
  self.registers=registers;self.clock=clock;self.parent_available=parent_available;self.requested=False;self.running=False;self.deadline=clock();self.pending=False
  self.record=dict(scope=__doc__,parent_available=parent_available,transition_ns=1000,requested=False,running=False,events=[])
 def validate(self,value):
  if self.registers[0x11c]&~0xf000 or value&0xfe0:raise RuntimeError('DSI1 clock requires an implemented PHY/source/divider backend')
  self.record['divider']=((self.registers[0x11c]>>12)&15)+1
  self.record['nominal_hz']=27000000//self.record['divider']
 def configure(self,value):
  if type(value) is not int or value<0 or value&~0xf000 or self.requested or self.running or self.registers[0xcc]&5:raise RuntimeError('Escape divider programming requires a disabled gate and PXO source')
 def request(self,value):
  self.validate(value);self.settle();requested=value&5==5
  if requested!=self.requested:
   self.requested=requested;self.pending=True;self.deadline=self.clock()+1000
   if not requested:self.running=False
   self.record['requested']=requested;self.record['events'].append(dict(operation='gate',virtual_ns=self.clock(),root=bool(value&4),branch=bool(value&1),requested=requested,deadline=self.deadline))
 def settle(self):
  self.validate(self.registers[0xcc])
  if not self.parent_available:self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=self.requested and self.parent_available;self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),running=self.running))
  self.record['running']=self.running
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def status(self):self.settle();return 0xffffffff ^ ((1<<1) if self.running else 0)
