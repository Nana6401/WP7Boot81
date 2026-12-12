"""Timed SR PLL2 virtual model. Nominal800MHz profile from donor DALConfig.

Direct sequence RESET_N ->5us -> BYPASS_N ->60us lock -> output enable.
Delays/upstream availability are explicit virtual assumptions; no phone clock
measurement. Only this firmware profile and direct mode are supported.
"""
PARAMS={0x320:0x3101d,0x324:17,0x328:27,0x32c:0xc20000}
class Pll2:
 def __init__(self,bank,clock,parent_available=True):
  self.bank=bank;self.clock=clock;self.parent_available=parent_available;self.reset_at=None;self.lock_at=None;self.locked=False
  self.record=dict(scope=__doc__,parent_available=parent_available,reference_hz=27000000,nominal_hz=800000000,locked=False,events=[])
 def valid(self):return all(self.bank.values.get(o)==v for o,v in PARAMS.items())
 def settle(self):
  mode=self.bank.values[0x31c]
  eligible=mode&6==6 and self.valid() and self.parent_available
  if not eligible:self.lock_at=None
  elif self.lock_at is None:self.lock_at=self.clock()+60000
  self.locked=bool(eligible and self.lock_at is not None and self.clock()>=self.lock_at)
  self.record['locked']=self.locked
 def hz(self):self.settle();return 800000000 if self.locked and self.bank.values[0x31c]&1 else 0
 def access(self,off,write=False,value=0):
  if not 0x31c<=off<=0x334 or off%4:raise RuntimeError('Unknown PLL2 register')
  self.settle()
  if write:
   if type(value) is not int or not 0<=value<=0xffffffff:raise RuntimeError('Invalid PLL2 value')
   if off==0x31c:
    old=self.bank.values[off]
    if value&~7 or (value&1 and (value&6!=6 or not self.locked)):raise RuntimeError('PLL2 output requires a valid locked source')
    reset_at=self.reset_at;lock_at=self.lock_at
    if value&4 and not old&4:reset_at=self.clock()
    if value&2 and not old&2:
     if not value&4 or reset_at is None or self.clock()-reset_at<5000:raise RuntimeError('PLL2 bypass release requires5us reset settling')
     lock_at=self.clock()+60000
    if value&6!=6:lock_at=None
    self.reset_at=reset_at;self.lock_at=lock_at;self.bank.values[off]=value
   else:
    masks={0x320:0x313ff,0x324:0x7ffff,0x328:0x7ffff,0x32c:0x0ffe0000}
    if self.bank.values[0x31c]&7 or off not in masks or value&~masks[off]:raise RuntimeError('PLL2 programming requires disabled source and supported parameter fields')
    self.bank.values[off]=value
   self.settle();self.record['events'].append(dict(offset=hex(off),value=value,virtual_ns=self.clock(),locked=self.locked))
   if len(self.record['events'])>128:del self.record['events'][:-128]
  if off==0x334:return 0x10000 if self.locked else 0
  return self.bank.values[off]
