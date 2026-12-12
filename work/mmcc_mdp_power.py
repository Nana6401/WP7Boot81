"""Bounded virtual VDD_MDP power switch, not regulator or display hardware.

Original donor name table binds control0x190 and predicate0x1a4 bit4.
Enable8, retention9 and clamp5 follow the donor sequence/common GFS layout.
Available upstream rail and2us ramp are explicit virtual assumptions.
Power status reports switch power only, never engine/PHY/transfer readiness.
"""
class MdpPower:
 control_offset=0x190
 control_mask=0x33f
 def __init__(self,registers,clock,rail_available=True):
  self.registers=registers;self.clock=clock;self.rail_available=rail_available;self.requested=bool(registers[self.control_offset]&0x100);self.powered=False;self.pending=False;self.deadline=clock()
  if self.requested:raise ValueError('MDP power model requires a disabled initial switch')
  self.record=dict(scope=__doc__,rail_available=rail_available,ramp_ns=2000,requested=False,powered=False,clamped=bool(registers[self.control_offset]&0x20),retention=bool(registers[self.control_offset]&0x200),events=[])
 def settle(self):
  if not self.rail_available:self.powered=False
  if self.pending and self.clock()>=self.deadline:
   self.powered=self.requested and self.rail_available;self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),powered=self.powered))
  self.record['powered']=self.powered
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def request(self,value):
  self.settle();enabled=bool(value&0x100)
  if enabled!=self.requested:
   self.requested=enabled;self.pending=True;self.deadline=self.clock()+2000
   if not enabled:self.powered=False
   self.record['events'].append(dict(operation='power_request',virtual_ns=self.clock(),enabled=enabled,deadline=self.deadline))
  self.record.update(requested=enabled,powered=self.powered,clamped=bool(value&0x20),retention=bool(value&0x200))
 def status(self):self.settle();return self.powered
