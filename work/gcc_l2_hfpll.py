"""Virtual L2 HFPLL at GCC3400; acpuclock-8960.c HFPLL register layout.
MODE0, CONFIG4,L8,Mc,N10,DROOP14. Mode0->2->(>=5us)6->(>=60us)7.
Explicit virtual27MHz parent, integer mode M0/N0-or1; L8..100.
Supported virtual analog profiles: donor preexisting CONFIG400000 or reference
7845c665, DROOP0, donor100c000 or reference108c000. They are simulation assumptions, not measured
phone parameters. Donor RVA1edf0 polls STATUS3420 bit12; derived timed lock only,
CPU clock-rate change, physical regulation or engine completion.
"""
class L2Hfpll:
 def __init__(self,registers,clock):
  self.registers=registers;self.clock=clock;self.parent_available=True;self.bypass_at=None;self.lock_at=None
  for off in range(0x3400,0x3418,4):registers.setdefault(off,0)
  if registers[0x3400]!=0:raise ValueError('L2 HFPLL must start disabled')
  self.record=dict(scope=__doc__,locked=False,output_hz=0,events=[])
 def owns(self,off):return off==0x3420 or 0x3400<=off<=0x3414 and off%4==0
 def valid(self):
  r=self.registers;return self.parent_available and 8<=r[0x3408]<=100 and r[0x340c]==0 and r[0x3410] in (0,1) and r[0x3404] in (0x400000,0x7845c665) and r[0x3414] in (0,0x100c000,0x108c000)
 def settle(self):
  mode=self.registers[0x3400];locked=bool(mode&6==6 and self.valid() and self.lock_at is not None and self.clock()>=self.lock_at)
  self.record.update(locked=locked,output_hz=27000000*self.registers[0x3408] if locked and mode&1 else 0)
 def read(self,off):
  if not self.owns(off):raise RuntimeError('Unknown L2 HFPLL register')
  self.settle();return (0x1000 if self.record['locked'] else 0) if off==0x3420 else self.registers[off]
 def write(self,off,value):
  if off==0x3420:raise RuntimeError('Read-only L2 HFPLL lock status')
  if not self.owns(off) or type(value) is not int or not 0<=value<=0xffffffff:raise RuntimeError('L2 HFPLL field/address')
  self.settle();old=self.registers[0x3400]
  if off==0x3400:
   if value==0:self.bypass_at=None;self.lock_at=None
   elif value==2:
    if old not in (0,2):raise RuntimeError('L2 HFPLL bypass sequence')
    if old==0:self.bypass_at=self.clock()
   elif value==6:
    if old not in (2,6) or self.bypass_at is None or self.clock()-self.bypass_at<5000 or not self.valid():raise RuntimeError('L2 HFPLL reset requires valid parameters and5us bypass delay')
    if old==2:self.lock_at=self.clock()+60000
   elif value==7:
    if old not in (6,7) or not self.record['locked']:raise RuntimeError('L2 HFPLL output requires60us settled lock')
   else:raise RuntimeError('Unsupported L2 HFPLL mode')
  else:
   if old!=0:raise RuntimeError('L2 HFPLL parameters require disabled mode')
   allowed={0x3404:(0,0x400000,0x7845c665),0x340c:(0,),0x3410:(0,1),0x3414:(0,0x100c000,0x108c000)}
   if off==0x3408:
    if not 0<=value<=100:raise RuntimeError('L2 HFPLL L range')
   elif value not in allowed[off]:raise RuntimeError('Unsupported L2 HFPLL parameter profile')
  self.registers[off]=value;self.settle();self.record['events'].append(dict(offset=hex(off),value=value,virtual_ns=self.clock(),locked=self.record['locked']));del self.record['events'][:-64]
