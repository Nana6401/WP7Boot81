"""SLIMbus BAM configuration using the existing legacy BAM backend.
Source devices-8960.c: physical28084000,8KiB,EE1 interrupt. bam_v1_3:
EE sources1800/mask1804 +80*ee. Explicit virtual profile16pipes/4EEs/rev13,
not measured Lumia hardware. No DMA backend or transfer completions.
"""
from qcom_bam_control import BamControl
BASE=0x28084000
class SlimbusBam(BamControl):
 def __init__(self):
  super().__init__(pipes=16,ees=4,revision=0x13);self.ee_masks=[0]*4;self.trust=[0]*16;self.trust_global=0;self.record.update(ee_masks=self.ee_masks,trust=self.trust,physical_base=hex(BASE),scope=__doc__)
 def ee(self,offset):
  if 0x1800<=offset<0x1a00 and (offset-0x1800)%0x80 in (0,4):return (offset-0x1800)//0x80,(offset-0x1800)%0x80
  return None
 def trust_index(self,offset):
  return (offset-0x30)//0x80 if 0x30<=offset<0x30+16*0x80 and (offset-0x30)%0x80==0 else None
 def read(self,u,offset,size,data):
  fifo=self.fifo(offset)
  if fifo and fifo[2]==0x18 and not hasattr(self,'dma_backend'):
   self.check(offset,size);value=fifo[1].get('producer',0);self.log(u,'read',offset,value);return value # Unsubmitted reset cursor, not a transfer completion.
  index=self.trust_index(offset)
  if index is not None or offset==0xff0:
   self.check(offset,size);value=self.trust[index] if index is not None else self.trust_global;self.log(u,'read',offset,value);return value
  e=self.ee(offset)
  if e is None:return super().read(u,offset,size,data)
  self.check(offset,size);index,reg=e
  sources=(1<<31) if self.state['irq_status']&self.state['irq_enable'] else 0
  for n,p in enumerate(self.pipes):
   if p['irq_status']&p['irq_enable']:sources|=1<<n
  value=self.ee_masks[index] if reg==4 else sources&self.ee_masks[index]
  self.log(u,'read',offset,value);return value
 def write(self,u,offset,size,value,data):
  index=self.trust_index(offset)
  if index is not None or offset==0xff0:
   self.check(offset,size)
   if value&~0x1f03 or any(p['ctrl']&2 for p in self.pipes):raise RuntimeError('Unsupported BAM trust fields or active pipe reconfiguration')
   if index is None:self.trust_global=value
   else:self.trust[index]=value
   self.record['trust_global']=self.trust_global;self.log(u,'write',offset,value);return
  e=self.ee(offset)
  if e is not None:
   self.check(offset,size);index,reg=e
   if reg!=4 or value&~(((1<<self.profile['pipes'])-1)|(1<<31)) or self.state['ctrl']&1:raise RuntimeError('Unsupported SLIMbus BAM EE configuration')
   self.ee_masks[index]=value;self.log(u,'write',offset,value);return
  super().write(u,offset,size,value,data)
  if offset==0xf80 and value&1:self.ee_masks[:]=[0]*4
