"""Virtual ROT AHB branch: requested gate, timed transition and derived halt bit.

Layout follows clock-8960.c rot_p_clk: AHB_EN bit12, DBG_BUS_VEC_F bit13.
The parent is an explicitly available virtual AHB input, not a phone measurement.
This model supplies no rotator engine, DMA completion or physical clock frequency.
"""
class RotAhbClock:
 control_offset=0x8
 enable_mask=1<<12
 status_offset=0x1dc
 halt_mask=1<<13
 def __init__(self,clock,parent_available=True,transition_ns=1000):
  if type(parent_available) is not bool or not 1<=transition_ns<=1000000:raise ValueError('Invalid virtual AHB clock profile')
  self.clock=clock;self.parent_available=parent_available;self.delay=transition_ns;self.requested=False;self.running=False;self.deadline=clock();self.pending=False
  self.record=dict(scope=__doc__,parent_available=parent_available,transition_ns=transition_ns,requested=False,running=False,events=[])
 def settle(self):
  if not self.parent_available:self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=self.requested and self.parent_available;self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),requested=self.requested,running=self.running))
  self.record['running']=self.running
 def request(self,enabled):
  self.settle()
  if enabled!=self.requested:
   self.requested=enabled;self.deadline=self.clock()+self.delay;self.pending=True
   self.record['requested']=enabled;self.record['events'].append(dict(operation='request',virtual_ns=self.clock(),enabled=enabled,deadline=self.deadline))
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def status(self):
  self.settle()
  # Unimplemented vector positions remain conservatively halted in this virtual
  # profile. Only the modeled branch may clear its halt bit; no blanket ready.
  return 0xffffffff ^ (self.halt_mask if self.running else 0)
