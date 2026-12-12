"""Virtual MDP root/branch gate with PXO input, no display engine backend.

clock-8960.c defines CC0xc0 root bit2/branch bit0 and halt0x1d0 bit10.
Only non-fractional PXO source0 in either bank is supported; inactive-bank reset pulses and zero MD refreshes are allowed. Parent
availability and1us gate latency are explicit virtual inputs, not measurements.
"""
class MdpClock:
 control_offset=0xc0
 status_offset=0x1d0
 enable_mask=0x805
 def __init__(self,registers,clock,parent_available=True):
  self.registers=registers;self.clock=clock;self.parent_available=parent_available;self.requested=False;self.running=False;self.deadline=clock();self.pending=False
  self.record=dict(scope=__doc__,parent_available=parent_available,transition_ns=1000,requested=False,running=False,events=[])
 def validate(self,value):
  if self.registers[0xd0]&0x3fffffff or value&0x7e0 or self.registers[0xd0]&(1<<(31-((value>>11)&1))):raise RuntimeError('MDP clock requires an implemented source/divider backend')
 def configure(self,offset,value):
  active=(self.registers[0xc0]>>11)&1
  if offset in (0xc4,0xc8):
   bank=0 if offset==0xc4 else 1
   if value!=0 or (bank==active and (self.requested or self.running)):raise RuntimeError('MDP MD refresh requires a zero value and an inactive bank')
  elif offset==0xd0:
   if value&~0xc0000000 or value&(1<<(31-active)):raise RuntimeError('MDP NS reset is limited to the inactive PXO bank')
  else:raise RuntimeError('Unsupported MDP source configuration')
 def request(self,value):
  self.validate(value);self.settle();requested=value&5==5
  if requested!=self.requested:
   self.requested=requested;self.pending=True;self.deadline=self.clock()+1000
   if not requested:self.running=False
   self.record['requested']=requested;self.record['events'].append(dict(operation='gate',virtual_ns=self.clock(),root=bool(value&4),branch=bool(value&1),requested=requested,deadline=self.deadline))
 def settle(self):
  self.validate(self.registers[0xc0])
  if not self.parent_available:self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=self.requested and self.parent_available;self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),running=self.running))
  self.record['running']=self.running
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def status(self):self.settle();return 0xffffffff ^ ((1<<10) if self.running else 0)
