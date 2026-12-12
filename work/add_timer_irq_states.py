from pathlib import Path
p=Path('work/qcom_timer_model.py');s=p.read_text().replace('self.match=0xffffffff','self.match=0xffffffff;self.irq_pending=False;self.last_check=0',1)
s=s.replace(' def count(self):\n  ticks=', ' def total(self):\n  ticks=',1).replace('  value=(self.value+ticks)&0xffffffff\n  return value%', '  return self.value+ticks\n def count(self):\n  value=self.total()&0xffffffff\n  return value%',1)
s=s.replace(' def freeze(self):self.value=self.count();self.epoch=self.clock()', ''' def poll_irq(self):
  now=self.total();period=self.match+1 if self.enable&2 else 1<<32
  if self.enable&1 and (now-self.match)//period>(self.last_check-self.match)//period:self.irq_pending=True
  self.last_check=now
  return self.irq_pending and bool(self.enable&1)
 def program_match(self,value):
  self.freeze();self.match=value;self.irq_pending=False;self.last_check=self.total()
 def freeze(self):
  self.poll_irq();self.value=self.count();self.epoch=self.clock();self.last_check=self.value''',1)
s=s.replace(' def clear(self):self.value=0;self.epoch=self.clock()', ' def clear(self):self.value=0;self.epoch=self.clock();self.last_check=0;self.irq_pending=False',1)
s=s.replace('if offset==base:timer.freeze();timer.match=value;return', 'if offset==base:timer.program_match(value);return',1);p.write_text(s)
p=Path('work/gicv2_model.py');s=p.read_text().replace('self.accesses=[]','self.accesses=[];self.levels={};self.acknowledgements=[];self.eois=[]',1)
needle=' def access(self,address,size,write=False,value=0):'
code=''' def set_line(self,irq,asserted):
  if not 0<=irq<288:raise ValueError('IRQ outside declared GIC range')
  self.levels[irq]=bool(asserted);bit=1<<(irq%32);bank=irq//32
  if asserted:self.pending[bank]|=bit
  else:self.pending[bank]&=~bit
 def priority(self,irq):return (self.words.get(0x400+(irq//4)*4,0)>>(8*(irq%4)))&255
 def next_irq(self):
  if not self.words.get(0,0)&3 or not self.cpu[0]&3:return 1023
  candidates=[]
  active_priority=min((self.priority(i) for i in range(288) if self.active[i//32]&(1<<(i%32))),default=256)
  for bank in range(9):
   bits=self.pending[bank]&self.enabled[bank]&~self.active[bank]
   while bits:
    bit=bits&-bits;irq=bank*32+bit.bit_length()-1;bits&=~bit;priority=self.priority(irq)
    if priority>=self.cpu[4] or priority>=active_priority:continue
    if irq>=32 and not (self.words.get(0x800+(irq//4)*4,0)>>(8*(irq%4)))&1:continue
    candidates.append((priority,irq))
  return min(candidates)[1] if candidates else 1023
 def acknowledge(self):
  irq=self.next_irq()
  if irq!=1023:
   bit=1<<(irq%32);self.pending[irq//32]&=~bit;self.active[irq//32]|=bit;self.acknowledgements.append(irq)
  return irq
'''
assert needle in s;s=s.replace(needle,code+needle,1)
s=s.replace("   if off in [0xc,0x20,0x18,0x28] and not write:return 1023", "   if off in [0xc,0x20] and not write:return self.acknowledge()\n   if off in [0x18,0x28] and not write:return self.next_irq()\n   if off==0x14 and not write:return min((self.priority(i) for i in range(288) if self.active[i//32]&(1<<(i%32))),default=255)",1)
s=s.replace('    if irq<1020:self.active[irq//32]&=~(1<<(irq%32))','    if irq<1020:\n     self.active[irq//32]&=~(1<<(irq%32));self.eois.append(irq)\n     if self.levels.get(irq,False):self.pending[irq//32]|=1<<(irq%32)',1);p.write_text(s)
