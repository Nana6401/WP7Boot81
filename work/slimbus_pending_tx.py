"""Bounded SLIMbus TX posting on a disconnected virtual bus.

Descriptors remain pending. No source/destination RAM writes, consumer advance,
completion status, IRQ, bus message delivery or peer response is produced.
"""
import struct
from slimbus_pending_rx import PendingRx

class PendingRxTx(PendingRx):
 def enable_tx_posting(self):
  if hasattr(self,'tx_pending'):raise ValueError('TX posting already installed')
  self.tx_pending={}
  self.record.update(tx_scope=__doc__,tx_pending=self.tx_pending,tx_submissions=0,tx_reset_cancellations=0)
 def doorbell(self,index,value):
  b=self.bam
  if type(index) is not int or not 0<=index<len(b.pipes) or type(value) is not int:raise RuntimeError('Invalid SLIMbus pipe/cursor')
  p=b.pipes[index]
  if p['ctrl']!=0x22:return super().doorbell(index,value)
  if b.state['ctrl']!=2 or p['reset']:raise RuntimeError('SLIMbus TX requires enabled system memory-to-device pipe')
  f=b.fifos[index];capacity=f['desc_bytes'];start=f.get('producer',0);consumer=f['consumer']
  if not 8<=capacity<=65528 or capacity&7 or value&7 or not 0<=value<capacity or not 0<=start<capacity or not 0<=consumer<capacity:raise RuntimeError('Invalid SLIMbus TX ring geometry')
  self.ordinary(f['desc_addr'],capacity)
  distance=(value-start)%capacity;free=(consumer-start-8)%capacity
  if distance>free:raise RuntimeError('SLIMbus TX producer would overrun unconsumed ring')
  existing=[e for q in self.tx_pending.values() for e in q];entries=[];cursor=start
  while cursor!=value:
   if len(entries)+len(existing)>=256:raise RuntimeError('SLIMbus TX pending descriptor ceiling')
   address,size,flags=struct.unpack('<IHH',bytes(self.u.mem_read(f['desc_addr']+cursor,8)))
   if not size or flags&~0xf000:raise RuntimeError('Unsupported SLIMbus TX descriptor size/flags')
   self.ordinary(address,size)
   if address<f['desc_addr']+capacity and f['desc_addr']<address+size:raise RuntimeError('SLIMbus TX overlaps descriptor ring')
   entries.append(dict(address=address,size=size,flags=flags,cursor=cursor));cursor=(cursor+8)%capacity
  if sum(e['size'] for e in entries+existing)>1048576:raise RuntimeError('SLIMbus TX pending byte ceiling')
  self.tx_pending.setdefault(index,[]).extend(entries);f['producer']=value;self.record['tx_submissions']+=len(entries)
 def update_irq(self):
  super().update_irq()
  for index in list(self.tx_pending):
   if self.bam.state['ctrl']&1 or self.bam.pipes[index]['reset']:
    self.record['tx_reset_cancellations']+=len(self.tx_pending.pop(index))
