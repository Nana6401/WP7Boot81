"""Virtual Donor DSI1 root/branch gate in an explicit PXO-only virtual scenario.

Original donor descriptor/programmer defines CC0x4c root bit2/branch bit0 and halt0x1d0 bit2.
Only non-fractional PXO, MD0 and dividers1..4 in NS bits15:14 are supported; bit7 pulses affect the unused M/N block only. Parent
availability and1us gate latency are explicit virtual inputs, not measurements.
"""
class DsiPxoClock:
 control_offset=0x4c
 status_offset=0x1d0
 enable_mask=5
 def __init__(self,registers,clock,parent_available=True):
  self.registers=registers;self.clock=clock;self.parent_available=parent_available;self.requested=False;self.running=False;self.deadline=clock();self.pending=False
  self.record=dict(scope=__doc__,parent_available=parent_available,transition_ns=1000,requested=False,running=False,events=[])
 def validate(self,value):
  if self.registers[0x54]&~0xc080 or self.registers[0x50]!=0 or value&0xfe0:raise RuntimeError('DSI1 clock requires an implemented PHY/source/divider backend')
  self.record['divider']=((self.registers[0x54]>>14)&3)+1
  self.record['nominal_hz']=27000000//self.record['divider']
 def configure(self,offset,value):
  active=self.requested or self.running or self.registers[0x4c]&5
  if offset==0x50:
   if value!=0 or active:raise RuntimeError('DSI MD refresh requires a disabled gate and zero M/N')
  elif offset==0x54:
   if value&~0xc080 or (active and (value&~0x80)!=(self.registers[0x54]&~0x80)):raise RuntimeError('DSI PXO divider must change while disabled; active writes permit M/N reset pulses only')
  else:raise RuntimeError('Unsupported DSI configuration')
 def request(self,value):
  self.validate(value);self.settle();requested=value&5==5
  if requested!=self.requested:
   self.requested=requested;self.pending=True;self.deadline=self.clock()+1000
   if not requested:self.running=False
   self.record['requested']=requested;self.record['events'].append(dict(operation='gate',virtual_ns=self.clock(),root=bool(value&4),branch=bool(value&1),requested=requested,deadline=self.deadline))
 def settle(self):
  self.validate(self.registers[0x4c])
  if not self.parent_available:self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=self.requested and self.parent_available;self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),running=self.running))
  self.record['running']=self.running
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def status(self):self.settle();return 0xffffffff ^ ((1<<2) if self.running else 0)
