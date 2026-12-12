"""Explicit diagnostic virtual time based on estimated guest instruction progress."""
class InstructionClock:
 def __init__(self,hz=1000000000):
  if not 1<=hz<=4000000000:raise ValueError('Invalid declared instruction rate')
  self.hz=hz;self.ns=0;self.fraction=0;self.instructions=0;self.wait_advances=0
 def now(self):return self.ns
 def advance_instructions(self,count):
  if count<0:raise ValueError('Negative instruction progress')
  delta,self.fraction=divmod(count*1000000000+self.fraction,self.hz);self.ns+=delta;self.instructions+=count
 def advance_wait(self,ns=10000):
  if not 0<=ns<=1000000:raise ValueError('Wait quantum out of bounds')
  self.ns+=ns;self.wait_advances+=1
