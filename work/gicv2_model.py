"""Single-CPU register model for a declared GICv2 control profile. No CPU IRQ injection."""
class GicV2:
 DIST=0x02000000;CPU=0x02002000
 def __init__(self,cpu_interfaces=2):
  if not isinstance(cpu_interfaces,int) or isinstance(cpu_interfaces,bool) or not 1<=cpu_interfaces<=8:raise ValueError('GIC CPU interfaces must be 1..8')
  self.cpu_interfaces=cpu_interfaces
  self.enabled=[0]*32;self.enabled[0]=0xffff;self.pending=[0]*32;self.active=[0]*32;self.words={};self.cpu={0:0,4:0xff,8:0,0x1c:0};self.accesses=[];self.levels={};self.acknowledgements=[];self.eois=[]
 def edge_triggered(self,irq):
  if not 0<=irq<288:raise ValueError('IRQ outside declared GIC range')
  if irq<16:return True
  word=0xc00+(irq//16)*4
  return bool(self.words.get(word,0)&(2<<((irq%16)*2)))
 def set_line(self,irq,asserted):
  if not 0<=irq<288:raise ValueError('IRQ outside declared GIC range')
  previous=self.levels.get(irq,False);self.levels[irq]=bool(asserted);bit=1<<(irq%32);bank=irq//32
  if self.edge_triggered(irq):
   if asserted and not previous:self.pending[bank]|=bit
  elif asserted:self.pending[bank]|=bit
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
 def access(self,address,size,write=False,value=0):
  if size not in [1,2,4] or address&(size-1):raise ValueError('Invalid GIC access size/alignment')
  base=self.DIST if self.DIST<=address<self.DIST+4096 else self.CPU if self.CPU<=address<self.CPU+4096 else None
  if base is None:raise ValueError('Unknown GIC address')
  off=address-base;word=off&~3;shift=(off&3)*8;mask=((1<<(size*8))-1)<<shift
  if base==self.CPU:
   if off in [0xc,0x20] and not write:return self.acknowledge()
   if off in [0x18,0x28] and not write:return self.next_irq()
   if off==0x14 and not write:return min((self.priority(i) for i in range(288) if self.active[i//32]&(1<<(i%32))),default=255)
   if word==0xfc and not write:return (0x0002043b>>shift)&((1<<(size*8))-1)
   if word in [0x10,0x24,0x1000] and write:
    irq=value&0x3ff
    if irq<1020:
     self.active[irq//32]&=~(1<<(irq%32));self.eois.append(irq)
     if self.levels.get(irq,False) and not self.edge_triggered(irq):self.pending[irq//32]|=1<<(irq%32)
    return 0
   if word not in self.cpu:raise ValueError('Unmodeled GICC register '+hex(off))
   if write:self.cpu[word]=(self.cpu[word]&~mask)|((value<<shift)&mask);return 0
   return (self.cpu[word]>>shift)&((1<<(size*8))-1)
  if word in [4,8] and not write:return (((8|((self.cpu_interfaces-1)<<5)) if word==4 else 0x43b)>>shift)&((1<<(size*8))-1)
  if word in [0xfe8,0xff0,0xff4,0xff8,0xffc] and not write:return ({0xfe8:0x20,0xff0:0xd,0xff4:0xf0,0xff8:5,0xffc:0xb1}[word]>>shift)&((1<<(size*8))-1)
  for start,bank,clear in [(0x100,self.enabled,False),(0x180,self.enabled,True),(0x200,self.pending,False),(0x280,self.pending,True),(0x300,self.active,False),(0x380,self.active,True)]:
   if start<=word<start+0x80:
    i=(word-start)//4
    if write:
     bits=(value<<shift)&mask
     if bank is self.enabled and i==0:bits&=0xffff0000
     bank[i]=bank[i]&~bits if clear else bank[i]|bits
     return 0
    return (bank[i]>>shift)&((1<<(size*8))-1)
  if word==0xf00 and write:
   raise ValueError('SGI routing/CPU delivery not implemented')
  allowed=word==0 or 0x80<=word<0x100 or 0x400<=word<0xd00
  if not allowed:raise ValueError('Unmodeled GICD register '+hex(off))
  default=0x01010101 if 0x800<=word<0x820 else 0xaaaaaaaa if word==0xc00 else 0
  old=self.words.get(word,default)
  if write:self.words[word]=(old&~mask)|((value<<shift)&mask);return 0
  return (old>>shift)&((1<<(size*8))-1)
