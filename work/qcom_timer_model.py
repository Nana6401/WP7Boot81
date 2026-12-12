"""Bounded donor-platform GPT/DGT MMIO clock model. No interrupt delivery or phone timing claim."""
import time
class Counter32:
 def __init__(self,hz,clock,enabled=True):
  self.hz=hz;self.clock=clock;self.value=0;self.epoch=clock();self.enable=int(enabled);self.match=0xffffffff;self.irq_pending=False;self.last_check=0
 def total(self):
  ticks=(self.clock()-self.epoch)*self.hz//1000000000 if self.enable&1 else 0
  return self.value+ticks
 def count(self):
  value=self.total()&0xffffffff
  return value%(self.match+1) if self.enable&2 else value
 def poll_irq(self):
  now=self.total();period=self.match+1 if self.enable&2 else 1<<32
  if self.enable&1 and (now-self.match)//period>(self.last_check-self.match)//period:self.irq_pending=True
  self.last_check=now
  return self.irq_pending and bool(self.enable&1)
 def program_match(self,value):
  self.freeze();self.match=value;self.irq_pending=False;self.last_check=self.total()
 def freeze(self):
  self.poll_irq();self.value=self.count();self.epoch=self.clock();self.last_check=self.value
 def set_enable(self,value):
  if value&~3:raise ValueError('Unsupported timer enable bits')
  self.freeze();self.enable=value
 def clear(self):self.value=0;self.epoch=self.clock();self.last_check=0;self.irq_pending=False
class QcomTimerBank:
 BASE=0x0200a000
 def __init__(self,clock=time.perf_counter_ns):
  self.clock=clock;self.gpt=Counter32(32768,clock);self.dgt=Counter32(6750000,clock);self.divider=3;self.reads=0;self.writes=[]
 def read32(self,offset):
  self.reads+=1
  for base,timer in [(4,self.gpt),(0x24,self.dgt)]:
   if offset==base:return timer.match
   if offset==base+4:return timer.count()
   if offset==base+8:return timer.enable
   if offset==base+12:return 0
  if offset==0x34:return self.divider
  if offset==0x88:return int(bool(self.dgt.enable&1))
  raise ValueError('Unmodeled timer read '+hex(offset))
 def write32(self,offset,value):
  self.writes.append(dict(offset=hex(offset),value=hex(value)))
  for base,timer in [(4,self.gpt),(0x24,self.dgt)]:
   if offset==base:timer.program_match(value);return
   if offset==base+8:timer.set_enable(value);return
   if offset==base+12:timer.clear();return
  if offset==0x34:
   if value!=3:raise ValueError('Only donor divide-by-four clock profile modeled')
   self.divider=value;return
  raise ValueError('Unmodeled timer write '+hex(offset))
def reserve_timer_page(descriptors,start=QcomTimerBank.BASE):
 end=start+4096;result=[];covered=0
 for item in descriptors:
  a=item['physical_start'];b=a+item['pages']*4096
  if b<=start or a>=end:result.append(dict(item));continue
  if item['type']!=7:raise ValueError('Timer page overlaps allocated/reserved memory')
  lo=max(a,start);hi=min(b,end);covered+=hi-lo
  if a<lo:result.append(dict(item,pages=(lo-a)//4096))
  result.append(dict(item,type=11,physical_start=lo,pages=(hi-lo)//4096,attributes=1,reason='Explicit donor timer MMIO control, not Lumia 800 RAM'))
  if hi<b:result.append(dict(item,physical_start=hi,pages=(b-hi)//4096))
 if covered!=4096:raise ValueError('Timer MMIO reservation did not cover exactly one page')
 return result

def create_timer_banks(clock=time.perf_counter_ns):
 return {base:QcomTimerBank(clock) for base in [0x0200a000,0x0208a000,0x0209a000]}
