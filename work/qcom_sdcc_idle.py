"""Bounded MSM SDCC host with optional explicit virtual MMC identification.

Layout follows Linux msm_sdcc.h and original sdbus reset routine. Initial
idle/no-response inputs,200ns register writes and command latencies are
simulation assumptions. CMD0 transmission and a bounded identification
profile use normal status/W1C/IRQ136. Data/DMA remain unsupported.
"""
BASE=0x12400000
class SdccIdle:
 def __init__(self,clock,gic=None):
  self.clock=clock;self.busy_until=clock();self.regs={o:0 for o in (0,4,8,12,0x24,0x28,0x2c,0x3c,0x40,0x58)}
  self.pending_busy=None
  self.gic=gic;self.pending_command=None;self.status_flags=0;self.command_events=[]
  from sdcc_read_fifo import ReadFifo
  self.fifo=ReadFifo()
  from sdcc_dml import Dml
  self.dml=Dml()
  self.capabilities=0
  self.record=dict(donor_capabilities=dict(offset='0x70',value=0,scope='Declared virtual absence of optional donor feature flags; not measured silicon capabilities'),scope=__doc__,registers=self.regs,accesses=[],busy_until=self.busy_until)
 def update_irq(self):
  if self.gic is not None:self.gic.set_line(136,bool((self.status_flags|(self.fifo.status() if hasattr(self,'fifo') else 0))&(self.regs[0x3c]|self.regs[0x40])))
 def poll(self):
  pending=self.pending_command
  if pending is not None and self.clock()>=pending['deadline']:
   self.pending_command=None;self.status_flags|=pending.get('completion',0x80)
   if pending.get('cancel_data'):
    if hasattr(self,'dma_backend'):self.dma_backend.cancel()
    self.fifo.arm(0,0)
   if 'write_request' in pending:self.dma_backend.submit_write(dict(pending['write_request'],program_enable=bool(pending.get('program_enable'))))
   if 'payload' in pending:
    if pending.get('dma_mode'):self.dma_backend.submit_payload(pending['payload'])
    else:self.fifo.load(pending['payload'])
   if pending.get('card_reply'):
    self.card.complete(pending)
    if pending['completion']==0x40:self.responses=pending['response'];self.response_command=pending['command']
   self.command_events.append(dict(command=pending['command'],argument=pending['argument'],completed_ns=self.clock(),result=('Command response timeout' if pending.get('completion')==4 else 'Card response received' if pending.get('completion')==0x40 else 'Host CPSM sent command without response')))
   if pending.get('busy_ns'):
    self.pending_busy=dict(pending,deadline=pending['deadline']+pending['busy_ns'])
   elif pending.get('program_enable') and 'write_request' not in pending:
    if self.pending_busy is not None:self.pending_busy['program_enable']=True
    else:self.status_flags|=0x800000
   if len(self.command_events)>64:del self.command_events[:-64]
  busy=getattr(self,'pending_busy',None)
  if busy is not None and self.clock()>=busy['deadline']:
   self.pending_busy=None
   if busy.get('program_enable'):self.status_flags|=0x800000
   if hasattr(self.card,'finish_busy'):self.card.finish_busy(busy)
   self.command_events.append(dict(command=busy['command'],phase='busy_released',completed_ns=self.clock(),argument=busy['argument']))
  if hasattr(self,'dma_backend'):self.dma_backend.poll()
  self.update_irq()
  for host in getattr(self,'extra_hosts',{}).values():host.poll()
 def reset(self,asserted):
  if asserted:
   if hasattr(self,'dma_backend'):self.dma_backend.cancel()
   self.dma_armed=False
   self.pending_command=None;self.pending_busy=None;self.status_flags=0
   if hasattr(self,'fifo'):self.fifo.arm(0,0)
   if hasattr(self,'responses'):self.responses=[0]*4;self.response_command=0
   for o in self.regs:self.regs[o]=0
   self.busy_until=self.clock();self.record['busy_until']=self.busy_until
  self.record['reset_asserted']=asserted;self.update_irq()
 def check(self,o,s):
  if s!=4 or o&3:raise RuntimeError('Unsupported SDCC access size/alignment')
 def log(self,op,o,v):
  self.record['accesses'].append(dict(operation=op,offset=hex(o),value=v))
  if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
 def read(self,u,o,s,data):
  self.check(o,s);self.poll()
  if 0x800<=o<0x840 and hasattr(self,'dml'):return self.dml.access(o-0x800)
  if o in self.regs:v=self.regs[o]
  elif o==0x70:v=self.capabilities
  elif o==0x6c:v=int(self.clock()<self.busy_until)
  elif o==0x34:v=0x40000|self.status_flags|(self.fifo.status() if hasattr(self,'fifo') and self.fifo.payload is not None else 0x80000)|(0x800 if self.pending_command is not None else 0)|((0x1000 if self.dma_backend.stage['direction']=='write' else 0x2000) if getattr(self,'dma_armed',False) and self.dma_backend.stage is not None else 0)
  elif 0x80<=o<=0xbc:
   v,complete=self.fifo.read_word()
   if complete:
    self.status_flags|=0x500
    if getattr(self,'card',None) is not None and hasattr(self.card,'finish_read'):self.card.finish_read()
   self.update_irq()
  elif o==0x10:v=getattr(self,'response_command',0)
  elif o in (0x14,0x18,0x1c,0x20):v=getattr(self,'responses',[0]*4)[(o-0x14)//4]
  elif o==0x30:
   engine=getattr(self,'dma_backend',None)
   v=engine.stage['bytes'] if getattr(self,'dma_armed',False) and engine is not None and engine.stage is not None else self.fifo.remaining() if hasattr(self,'fifo') else 0
  elif o==0x44:v=self.fifo.words() if hasattr(self,'fifo') else 0
  else:raise RuntimeError('Unmodeled SDCC read '+hex(o))
  self.log('read',o,v);return v
 def write(self,u,o,s,v,data):
  self.check(o,s)
  if 0x800<=o<0x840 and hasattr(self,'dml'):return self.dml.access(o-0x800,True,v)
  if self.record.get('reset_asserted'):raise RuntimeError('SDCC configuration while reset asserted')
  masks={0:0x3ff,4:0x1ffff,8:0xffffffff,12:0x1fffff,0x24:0xffffffff,0x28:0x1ffffff,0x2c:0xffff,0x3c:0xaaa7ff,0x40:0x2aa000,0x58:0xffffffff,0x38:0x7ffffff}
  if o not in masks or v&~masks[o]:raise RuntimeError('Unsupported SDCC configuration '+hex(o)+' value '+hex(v))
  if o==12 and v&0x400:
   if getattr(self,'card',None) is not None:
    if v&~0x3cff or (v&63==0 and v&0x40) or (v&63!=0 and not v&0x40 and not (v&63==7 and self.regs[8]==0)):raise RuntimeError('Unsupported MMC command control flags')
    if bool(v&0x80)!=(v&63 in (2,9,10)):raise RuntimeError('MMC response length flags disagree with command')
    if v&0x2000 and v&63!=12:raise RuntimeError('MMC abort flag requires STOP_TRANSMISSION')
    if v&0x800 and v&63 not in (6,7,12,13,24,25):raise RuntimeError('Unimplemented MMC busy command')
    reply=self.card.prepare(v&63,self.regs[8],self.regs[0x28] or 512)
    if 'write_request' in reply:
     if not hasattr(self,'dma_backend') or self.dma_backend.stage is None or self.dma_backend.stage['direction']!='write' or reply['write_request']['bytes']!=self.dma_backend.stage['bytes']:raise RuntimeError('MMC write command without a matching consumer DMA stage')
    if 'payload' in reply:
     if getattr(self,'dma_armed',False):
      if self.dma_backend.stage is None or self.dma_backend.stage['direction']!='read' or len(reply['payload'])!=self.dma_backend.stage['bytes']:raise RuntimeError('MMC read command without matching DML DMA stage')
     elif not self.fifo.armed or self.fifo.payload is not None:raise RuntimeError('MMC read command without an empty armed PIO FIFO')
   elif v not in (0x400,0x448) or (v==0x448 and self.regs[8]!=0x1aa):raise RuntimeError('SDCC command requires a card command backend: '+hex(v))
   if self.pending_command is not None:raise RuntimeError('SDCC command already active')
   if getattr(self,'pending_busy',None) is not None and v&63 not in (0,12,13):raise RuntimeError('SDCC card busy')
   if self.regs[0]&3!=3 or not self.regs[4]&0x100:raise RuntimeError('SDCC command requires power and clock')
  if o==0x2c and v&1 and not getattr(getattr(self,'card',None),'ext_csd',None):raise RuntimeError('SDCC transfer requires a data backend')
  if o==0x2c and hasattr(self,'fifo'):
   if v&8:
    if not hasattr(self,'dma_backend') or v not in (0x2008,0x2009,0x200a,0x200b) or not 512<=self.regs[0x28]<=1048576 or self.regs[0x28]%512:raise RuntimeError('Unsupported SDCC DMA transfer geometry')
    self.dma_armed=bool(v&1);self.fifo.arm(0,0)
   else:
    self.dma_armed=False
    if hasattr(self,'dma_backend') and self.dma_backend.stage is not None and self.regs[0x2c]&1 and not v&1:self.dma_backend.cancel()
    self.fifo.arm(v,self.regs[0x28])
  self.poll()
  if o==0x38:self.status_flags&=~v
  else:self.regs[o]=v
  if o==12:
   if v&0x400:self.pending_command=dict(command=v&63,argument=self.regs[8],deadline=self.clock()+(160000 if v==0x448 else 10000),completion=4 if v==0x448 else 0x80)
   else:self.pending_command=None
   if v&0x400 and getattr(self,'card',None) is not None:self.pending_command.update(reply,card_reply=True,deadline=self.clock()+reply['latency_ns'],program_enable=bool(v&0x800),dma_mode=bool(getattr(self,'dma_armed',False)) or 'write_request' in reply)
  self.update_irq()
  self.busy_until=self.clock()+200;self.record['busy_until']=self.busy_until;self.log('write',o,v)
