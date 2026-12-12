"""Bounded SDCC1 RAM DMA and checkpointed COW media; immutable base stays read-only.

Legacy v1.3 descriptors: address32,size16,flags16. DML selects producer read
or consumer write pipes. At most256 descriptors/1MiB and ordinary advertised
RAM, with INT/EOT/EOB/NWD flags. Validate the whole batch before data commits.
Read completion follows guest RAM writes; write completion follows overlay
updates, then a separate100us virtual card busy interval. DMA latency10us is
an explicit simulation assumption. Base image and command DMA are never written.
"""
import struct
from unicorn import UC_MEM_WRITE_UNMAPPED
class BamRead:
 def __init__(self,g,bam,sd):
  self.g=g;self.u=g['u'];self.clock=g['instruction_clock'].now;self.bam=bam;self.sd=sd;self.gic=g['gic_model']
  self.stage=None;self.queue=None;self.payload=None;self.write_request=None;self.deadline=None
  self.record=dict(scope=__doc__,transfers=[],bytes_written=0,descriptor_count=0)
 def ordinary(self,address,size):
  if not isinstance(address,int) or not 0<=address<address+size<=1<<32:raise RuntimeError('BAM DMA address overflow/empty span')
  ranges=getattr(self.u,'_native_restartable_ram_ranges',())
  if not any(a<=address and address+size<=b for a,b in ranges):raise RuntimeError('BAM DMA outside advertised ordinary RAM')
  for (a,b) in getattr(self.u,'_checkpoint_mmio',{}):
   if address<b and a<address+size:raise RuntimeError('BAM DMA intersects MMIO')
 def backed(self,address,size,write=False):
  self.ordinary(address,size)
  cursor=address;end=address+size
  while cursor<end:
   region=next(((a,b,p) for a,b,p in self.u.mem_regions() if a<=cursor<=b),None)
   if region is None:
    demand=self.g.get('demand_ram')
    if not write or demand is None or not demand.try_back(self.u,UC_MEM_WRITE_UNMAPPED,cursor,min(end-cursor,4096)):raise RuntimeError('BAM DMA RAM span lacks backing')
    continue
   if not region[2]&(2 if write else 1):raise RuntimeError('BAM DMA RAM protection mismatch')
   cursor=min(end,region[1]+1)
 def start(self,producer,value):
  d=self.sd.dml
  if value!=1 or self.stage is not None:raise RuntimeError('Unsupported/busy DML start')
  if producer:
   pipe=d.regs[0x1c]&31;length=d.regs[0x28]
   if d.regs[0]&0x1000f!=1 or d.regs[0x24]!=512 or d.regs[0x14]!=4096:raise RuntimeError('Unsupported DML/BAM read geometry/routing')
  else:
   pipe=(d.regs[0x1c]>>16)&31;length=self.sd.regs[0x28]
   if not hasattr(self.sd.card,'storage') or d.regs[0]&0x1000f!=4 or d.regs[0x18]!=4096:raise RuntimeError('Unsupported DML/BAM COW-write geometry/routing')
  if pipe>=len(self.bam.pipes) or not 0<length<=1048576 or length%512:raise RuntimeError('DML/BAM block length or pipe out of range')
  self.stage=dict(pipe=pipe,bytes=length,direction='read' if producer else 'write')
  d.producer_active=producer;d.consumer_active=not producer
 def doorbell(self,index,value):
  b=self.bam
  if self.stage is None or index!=self.stage['pipe'] or value&~0xffff or value&7 or self.queue is not None:raise RuntimeError('Unsupported/busy BAM read doorbell')
  p=b.pipes[index];f=b.fifos[index];capacity=f['desc_bytes'];start=f['consumer']
  expected=0x2a if self.stage['direction']=='read' else 0x22
  if b.state['ctrl']!=2 or p['reset'] or p['ctrl']&0x2a!=expected:raise RuntimeError('BAM pipe direction/global control unavailable')
  if not 8<=capacity<=65528 or capacity&7 or not 0<=start<capacity or not 0<=value<capacity or start==value:raise RuntimeError('Invalid BAM descriptor ring offsets/size')
  self.backed(f['desc_addr'],capacity)
  entries=[];cursor=start;total=0
  while cursor!=value:
   if len(entries)>=256:raise RuntimeError('BAM descriptor batch exceeds256')
   address,size,flags=struct.unpack('<IHH',bytes(self.u.mem_read(f['desc_addr']+cursor,8)))
   if not size or flags&~0xf000:raise RuntimeError('Unsupported BAM descriptor size/flags (command DMA rejected)')
   self.ordinary(address,size)
   if address<f['desc_addr']+capacity and f['desc_addr']<address+size:raise RuntimeError('BAM destination overlaps its descriptor ring')
   if any(address<a+n and a<address+size for a,n,_ in entries):raise RuntimeError('Overlapping BAM data destinations')
   total+=size
   if total>1048576:raise RuntimeError('BAM descriptor payload exceeds1MiB')
   entries.append((address,size,flags));cursor=(cursor+8)%capacity
  if self.stage is not None and total!=self.stage['bytes']:raise RuntimeError('BAM descriptor/DML lengths disagree')
  f['producer']=value
  self.queue=dict(pipe=index,end=value,entries=entries,bytes=total,ring_addr=f['desc_addr'],ring_bytes=capacity)
 def submit_payload(self,payload):
  if self.payload is not None:raise RuntimeError('BAM read payload already pending')
  if self.stage is None or self.stage['direction']!='read' or len(payload)!=self.stage['bytes']:raise RuntimeError('SDCC payload/DML length mismatch')
  self.payload=bytes(payload)
 def submit_write(self,request):
  if self.write_request is not None or self.stage is None or self.stage['direction']!='write' or request['bytes']!=self.stage['bytes']:raise RuntimeError('SDCC write/DML length or direction mismatch')
  self.sd.card.storage.bounds(request['sector'],request['bytes']);self.write_request=dict(request)
 def irq_sources(self):
  b=self.bam;bits=sum(1<<i for i,p in enumerate(b.pipes) if p['irq_status']&p['irq_enable'])
  if b.state['irq_status']&b.state['irq_enable']:bits|=1<<31
  return bits
 def update_irq(self):self.gic.set_line(130,bool(self.irq_sources()&self.bam.state['irq_mask']))
 def poll(self):
  self.update_irq()
  if self.stage is None or self.queue is None:return
  writing=self.stage['direction']=='write'
  if writing and self.write_request is None or not writing and self.payload is None:return
  if self.sd.regs[0x2c]&9!=9:return
  if bool(self.sd.regs[0x2c]&2)==writing:raise RuntimeError('SDCC DMA direction disagrees with DML stage')
  q=self.queue;b=self.bam;p=b.pipes[q['pipe']]
  length=self.write_request['bytes'] if writing else len(self.payload)
  if q['bytes']!=length or q['bytes']!=self.stage['bytes']:raise RuntimeError('DMA staged lengths disagree')
  expected=0x22 if writing else 0x2a
  if b.state['ctrl']!=2 or p['reset'] or p['ctrl']&0x2a!=expected:raise RuntimeError('BAM transfer lost active pipe/direction')
  if self.deadline is None:self.deadline=self.clock()+10000;return
  if self.clock()<self.deadline:return
  for address,size,flags in q['entries']:self.backed(address,size,not writing)
  if writing:
   gathered=b''.join(bytes(self.u.mem_read(address,size)) for address,size,flags in q['entries'])
   self.sd.card.storage.write(self.write_request['sector'],gathered)
  # No guest data writes occur before every descriptor/destination passes.
  offset=0;irqs=0
  for address,size,flags in q['entries']:
   if not writing:self.u.mem_write(address,self.payload[offset:offset+size])
   offset+=size
   if flags&0x8000:irqs|=1
   if flags&0x4000:irqs|=0x20
  b.fifos[q['pipe']]['consumer']=q['end'];p['irq_status']|=irqs
  self.sd.dml.producer_active=False;self.sd.dml.consumer_active=False;self.sd.status_flags|=0x500
  if writing:
   request=self.write_request;card=self.sd.card;card.state='program';card.record['state']=card.state
   after='receive' if getattr(card,'multi_write',False) and not getattr(card,'auto_stop',False) else 'transfer'
   self.sd.pending_busy=dict(command=request['command'],argument=request['sector'],deadline=self.clock()+100000,busy_next_state=after,program_enable=request['program_enable'])
   self.record['bytes_read_from_ram']=self.record.get('bytes_read_from_ram',0)+offset
  else:
   self.sd.card.finish_read();self.record['bytes_written']+=offset
  self.record['descriptor_count']+=len(q['entries'])
  self.record['transfers'].append(dict(direction='write_cow' if writing else 'read_to_ram',bytes=offset,descriptors=len(q['entries']),consumer=q['end'],completed_ns=self.clock()))
  if len(self.record['transfers'])>64:del self.record['transfers'][:-64]
  self.stage=None;self.queue=None;self.payload=None;self.write_request=None;self.deadline=None
  self.update_irq();self.sd.update_irq()
 def cancel(self):
  self.stage=None;self.queue=None;self.payload=None;self.write_request=None;self.deadline=None
  self.sd.dml.producer_active=False;self.sd.dml.consumer_active=False
