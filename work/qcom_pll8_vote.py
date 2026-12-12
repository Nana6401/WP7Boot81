"""Explicit donor PLL8 handoff and timed virtual APPS vote, not phone hardware.

DALConfig source18 supplies 27MHz*(14+2/9)=384MHz. Original ClockDxe ARM
programming and FSM-arm routines reconstruct the five parameter registers.
The 60us transition is a declared virtual latency, not a measured lock time.
Only vote bit8 and PLL8 status bit16 are implemented; other votes fail.
"""
FIRMWARE_PLL8={0x3140:0x104800,0x3144:0x3100e,0x3148:2,0x314c:9,0x3154:0xc00000}
class Pll8Vote:
 def __init__(self,bank,clock,parent_available=True,delay_ns=60000):
  if type(parent_available) is not bool or not 1<=delay_ns<=1000000:raise ValueError('Invalid virtual PLL8 profile')
  self.bank=bank;self.clock=clock;self.parent_available=parent_available;self.delay_ns=delay_ns
  self.votes=0;self.pending=False;self.running=False;self.deadline=clock()
  self.record=dict(scope=__doc__,parent_available=parent_available,reference_hz=27000000,nominal_hz=384000000,delay_ns=delay_ns,votes=0,running=False,events=[])
 def valid(self):return all(self.bank.values.get(o)==v for o,v in FIRMWARE_PLL8.items())
 def settle(self):
  if not self.parent_available or not self.valid():self.running=False
  if self.pending and self.clock()>=self.deadline:
   self.running=bool(self.votes&0x100) and self.parent_available and self.valid();self.pending=False
   self.record['events'].append(dict(operation='settled',virtual_ns=self.clock(),running=self.running))
  self.record['running']=self.running
  if len(self.record['events'])>64:del self.record['events'][:-64]
 def write(self,value):
  audio=getattr(self,'audio_backend',None);allowed=0x110 if audio is not None else 0x100
  if type(value) is not int or value<0 or value&~allowed:raise RuntimeError('Unmodeled PLL vote bits '+hex(value))
  if value&0x100 and not self.valid():raise RuntimeError('PLL8 vote rejected: firmware parameters or FSM state invalid')
  if value&0x10 and not audio.valid():raise RuntimeError('Audio PLL vote parameters invalid')
  self.settle()
  if audio is not None:audio.write(bool(value&0x10))
  if value!=self.votes:
   changed=(value^self.votes)&0x100;self.votes=value
   if changed:self.pending=True;self.deadline=self.clock()+self.delay_ns
   # Removing the vote immediately removes lock; completion can settle later.
   if not value&0x100:self.running=False
   self.record['votes']=value;self.record['running']=self.running
   self.record['events'].append(dict(operation='vote',value=value,virtual_ns=self.clock(),deadline=self.deadline))
 def status(self):self.settle();return 0x10000 if self.running else 0
 def in_use(self):return bool(self.votes) or self.pending or self.running

def install_handoff(bank,clock):
 if getattr(bank,'vote_backend',None) is not None:raise ValueError('PLL8 handoff already installed')
 reads=bank.record['reads']
 if len(reads)>=128 or any(0x3140<=int(e['offset'],16)<=0x3158 for e in reads):raise ValueError('Cannot refine previously observed PLL8 inputs')
 previous={o:bank.values[o] for o in FIRMWARE_PLL8}
 if any(previous.values()):raise ValueError('Unexpected preexisting PLL8 parameters')
 bank.values.update(FIRMWARE_PLL8)
 bank.vote_backend=Pll8Vote(bank,clock)
 bank.record['pll8_firmware_handoff']=dict(scope='Explicit refinement of unobserved virtual inputs, reconstructed from original donor firmware; not execution of firmware in this saved CPU',previous={hex(k):v for k,v in previous.items()},registers={hex(k):v for k,v in FIRMWARE_PLL8.items()},evidence='outputs/verification/pll8-donor-firmware-20261123.json',guest_reads_before_refinement=0)
 bank.record['pll8_votes']=bank.vote_backend.record
 bank.record['scope']=__doc__
 bank.record['mode']='PLL8 firmware profile and timed APPS votes; other PLL activation remains unsupported'
