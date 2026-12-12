"""Timed PLL4/LCC PLL0 vote for the guest-programmed393.216MHz profile.

PXO27MHz*(14+634/1125); FSM mode104800. Vote bit4 and status bit16
follow clock-8960.c pll4_clk.60us is a virtual lock delay, not measured hardware.
"""
PARAMETERS={0:0x104800,4:14,8:634,12:1125,16:0,20:0xc00000}
class AudioPllVote:
 def __init__(self,bank,clock,parent_available=True):
  self.bank=bank;self.clock=clock;self.parent_available=parent_available;self.voted=False;self.pending=False;self.running=False;self.deadline=clock()
  self.record=dict(scope=__doc__,voted=False,running=False,delay_ns=60000,reference_hz=27000000,nominal_hz=393216000,events=[])
 def valid(self):return all(self.bank.values.get(k)==v for k,v in PARAMETERS.items())
 def settle(self):
  if not self.parent_available or not self.valid():self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=self.voted and self.parent_available and self.valid();self.pending=False
  self.record['running']=self.running
 def write(self,enabled):
  if type(enabled) is not bool or enabled and not self.valid():raise RuntimeError('Audio PLL vote requires the verified393.216MHz parameters')
  self.settle()
  if enabled!=self.voted:
   self.voted=enabled;self.pending=True;self.deadline=self.clock()+60000
   if not enabled:self.running=False
   self.record['voted']=enabled;self.record['running']=self.running;self.record['events'].append(dict(voted=enabled,at_ns=self.clock(),deadline=self.deadline))
   if len(self.record['events'])>64:del self.record['events'][:-64]
 def status(self):self.settle();return 0x10000 if self.running else 0
 def hz(self):return 393216000 if self.status() else 0
 def in_use(self):return self.voted or self.pending or self.running
