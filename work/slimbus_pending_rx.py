"""Bounded SLIMbus BAM RX posting with no attached peer or data delivery.
Only system-mode device-to-memory pipes are accepted. Producer cursor records
validated submissions; consumer stays unchanged. No RAM data writes, completion
flags, IRQs, peer messages or TX execution. Reset cancels queued receives.
"""
import struct
class PendingRx:
 def __init__(self,u,bam):self.u=u;self.bam=bam;self.pending={};self.record=dict(scope=__doc__,pending=self.pending,submissions=0,reset_cancellations=0)
 def ordinary(self,address,size):
  if type(address) is not int or not 0<=address<address+size<=1<<32:raise RuntimeError('SLIMbus RX address overflow/empty span')
  if not any(a<=address and address+size<=b for a,b in getattr(self.u,'_native_restartable_ram_ranges',())):raise RuntimeError('SLIMbus RX outside declared ordinary RAM')
  if any(address<b and a<address+size for a,b in getattr(self.u,'_checkpoint_mmio',{})):raise RuntimeError('SLIMbus RX intersects MMIO')
  cursor=address
  while cursor<address+size:
   region=next(((a,b,p) for a,b,p in self.u.mem_regions() if a<=cursor<=b),None)
   if region is None or region[2]&3!=3:raise RuntimeError('SLIMbus RX lacks backed writable RAM')
   cursor=min(address+size,region[1]+1)
 def doorbell(self,index,value):
  b=self.bam
  if type(index) is not int or not 0<=index<len(b.pipes) or type(value) is not int:raise RuntimeError('Invalid SLIMbus RX pipe/cursor')
  p=b.pipes[index];f=b.fifos[index];capacity=f['desc_bytes'];start=f.get('producer',0);consumer=f['consumer']
  if b.state['ctrl']!=2 or p['reset'] or p['ctrl']!=0x2a:raise RuntimeError('SLIMbus RX requires enabled system device-to-memory pipe; TX unsupported')
  if not 8<=capacity<=65528 or capacity&7 or value&7 or not 0<=value<capacity or not 0<=start<capacity or not 0<=consumer<capacity:raise RuntimeError('Invalid SLIMbus RX ring geometry')
  self.ordinary(f['desc_addr'],capacity)
  distance=(value-start)%capacity;free=(consumer-start-8)%capacity
  if distance>free:raise RuntimeError('SLIMbus RX producer would overrun unconsumed ring')
  entries=[];cursor=start;existing=[e for q in self.pending.values() for e in q]
  while cursor!=value:
   if len(entries)+len(existing)>=256:raise RuntimeError('SLIMbus RX pending descriptor ceiling')
   address,size,flags=struct.unpack('<IHH',bytes(self.u.mem_read(f['desc_addr']+cursor,8)))
   if not size or flags&~0xf000:raise RuntimeError('Unsupported SLIMbus RX descriptor size/flags')
   self.ordinary(address,size)
   if address<f['desc_addr']+capacity and f['desc_addr']<address+size:raise RuntimeError('SLIMbus RX overlaps descriptor ring')
   if any(address<e['address']+e['size'] and e['address']<address+size for e in entries+existing):raise RuntimeError('SLIMbus RX destination overlap')
   entries.append(dict(address=address,size=size,flags=flags,cursor=cursor));cursor=(cursor+8)%capacity
  if sum(e['size'] for e in entries+existing)>1048576:raise RuntimeError('SLIMbus RX pending byte ceiling')
  self.pending.setdefault(index,[]).extend(entries);f['producer']=value;self.record['submissions']+=len(entries)
 def update_irq(self):
  for index in list(self.pending):
   if self.bam.state['ctrl']&1 or self.bam.pipes[index]['reset']:
    self.record['reset_cancellations']+=len(self.pending.pop(index))
  # This no-peer backend never raises an IRQ or completes a receive.
 def irq_sources(self):
  b=self.bam;result=(1<<31) if b.state['irq_status']&b.state['irq_enable'] else 0
  for index,p in enumerate(b.pipes):
   if p['irq_status']&p['irq_enable']:result|=1<<index
  return result
