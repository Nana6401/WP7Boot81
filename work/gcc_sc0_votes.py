"""Finite SC0 apps clock votes at3080 from clock-8960.c.

ADM0 main/bus bits2/3, RPM RAM6, SSBI7, PMIC arbiters8/9, PRNG10.
External votes are explicitly zero; virtual bus parent is available. PRNG gate
requires the existing PLL8 lock.1us gate timing is synthetic; no peripheral
operation, DMA, entropy, or PMIC response is implemented by these clock votes.
"""
class Sc0Votes:
 PROFILES={2:(0x2fdc,14),3:(0x2fdc,13),6:(0x2fd8,12),7:(0x2fd8,23),8:(0x2fd8,22),9:(0x2fd8,21),10:(0x2fd8,10)}
 def __init__(self,clock,pll8):
  self.clock=clock;self.pll8=pll8;self.votes=0;self.parent_available=True;self.deadlines={bit:clock() for bit in self.PROFILES}
  self.record=dict(scope=__doc__,votes=0,external_votes=0,events=[],transition_ns=1000)
 def owns(self,off):return off in (0x3080,0x2fd8,0x2fdc)
 def write(self,off,value):
  allowed=sum(1<<bit for bit in self.PROFILES)
  if off!=0x3080 or type(value) is not int or value<0 or value&~allowed:raise RuntimeError('Unsupported SC0 vote bit or status write')
  for bit in self.PROFILES:
   if (value^self.votes)&(1<<bit):self.deadlines[bit]=self.clock()+1000
  self.votes=value;self.record['votes']=value;self.record['events'].append(dict(votes=value,at_ns=self.clock()))
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def read(self,off):
  if off==0x3080:return self.votes
  if off not in (0x2fd8,0x2fdc):raise RuntimeError('Unknown SC0 clock status')
  result=0xffffffff
  for bit,(register,halt) in self.PROFILES.items():
   parent=self.parent_available and (bit!=10 or bool(self.pll8.status()))
   if register==off and self.votes&(1<<bit) and parent and self.clock()>=self.deadlines[bit]:result&=~(1<<halt)
  return result
