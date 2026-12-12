"""Declared virtual MMC-only identification state; no card identity or media.

CMD0 enters idle; SD probes8/5/55 receive no response in that state.
CMD1 reports explicit virtual OCR voltage0x00ff8000/sector-mode support,
with1ms power-up delay. These are simulator inputs, not Lumia card data.
Further identification and all data commands remain unsupported.
"""

def crc7(data):
 crc=0
 for byte in data:
  for bit in range(7,-1,-1):
   feedback=((crc>>6)^((byte>>bit)&1))&1;crc=(crc<<1)&127
   if feedback:crc^=9
 return crc

def response_words(data):return [int.from_bytes(data[n:n+4],'big') for n in range(0,16,4)]

def synthetic_cid():
 data=bytes([0xfe,2,0])+b'WPBOOT'+bytes([0x10])+bytes.fromhex('00000001')+bytes([0x11])
 return response_words(data+bytes([(crc7(data)<<1)|1]))

def synthetic_csd():
 value=(3<<126)|(4<<122)|(0x0e<<112)|(0x32<<96)|(0x5b5<<84)|(9<<80)|(0xfff<<62)|(7<<47)|(31<<42)|(31<<37)|(2<<26)|(9<<22)
 data=(value>>8).to_bytes(15,'big');return response_words(data+bytes([(crc7(data)<<1)|1]))

class MmcIdentification:
 def __init__(self,clock,last_reset_ns=None):
  self.rca=0;self.cid=synthetic_cid();self.csd=synthetic_csd()
  self.clock=clock;self.state='idle';self.ready_at=(clock() if last_reset_ns is None else last_reset_ns)+1000000
  self.record=dict(scope=__doc__,state=self.state,ready_at=self.ready_at)
 def prepare(self,command,argument,read_length=512):
  if command==0:return dict(completion=0x80,response=[0]*4,next_state='idle',latency_ns=10000)
  if self.state=='idle' and command in (5,8,55):return dict(completion=4,response=[0]*4,next_state=self.state,latency_ns=160000)
  if self.state in ('idle','ready') and command==1:
   ocr=0x00ff8000;compatible=bool(argument&ocr);ready=self.clock()>=self.ready_at
   response=ocr|(argument&0x40000000)|(0x80000000 if ready else 0)
   return dict(completion=0x40,response=[response,0,0,0],next_state='ready' if compatible and ready else self.state,latency_ns=10000)
  if self.state=='ready' and command==2:return dict(completion=0x40,response=self.cid[:],next_state='ident',latency_ns=10000)
  if self.state=='ident' and command==3 and argument&0xffff==0 and argument>>16:
   return dict(completion=0x40,response=[0x700,0,0,0],next_state='standby',next_rca=argument>>16,latency_ns=10000)
  if self.state=='standby' and argument==self.rca<<16 and command in (9,10):
   return dict(completion=0x40,response=(self.csd if command==9 else self.cid)[:],next_state=self.state,latency_ns=10000)
  if self.state in ('standby','transfer') and command==7 and argument==0:
   return dict(completion=0x80,response=[0]*4,next_state='standby',latency_ns=10000)
  if self.state in ('standby','transfer') and command==7 and argument==self.rca<<16:
   return dict(completion=0x40,response=[0x900,0,0,0],next_state='transfer',latency_ns=10000,busy_ns=100000)
  if self.state in ('standby','transfer','program','data','receive') and command==13 and argument==self.rca<<16:
   return dict(completion=0x40,response=[(3 if self.state=='standby' else 7 if self.state=='program' else 5 if self.state=='data' else 6 if self.state=='receive' else 4)<<9|(0 if self.state in ('program','data','receive') else 0x100),0,0,0],next_state=self.state,preserve_state=True,latency_ns=10000)
  if self.state=='transfer' and command==16:
   if argument!=512:raise RuntimeError('Virtual sector-addressed MMC requires512-byte blocks')
   return dict(completion=0x40,response=[0x900,0,0,0],next_state=self.state,latency_ns=10000)
  if self.state=='transfer' and command==23:
   if not 0<argument<=2048:raise RuntimeError('Unsupported MMC block count')
   return dict(completion=0x40,response=[0x900,0,0,0],next_state=self.state,latency_ns=10000,set_block_count=argument)
  if self.state in ('data','transfer','receive','program') and command==12:
   return dict(completion=0x40,response=[0x900,0,0,0],next_state='program',latency_ns=10000,busy_ns=100000,busy_next_state='transfer',cancel_data=True)
  if self.state=='transfer' and command in (17,18) and hasattr(self,'media'):
   if not 512<=read_length<=1048576 or read_length%512 or (command==17 and read_length!=512):raise RuntimeError('Unsupported bounded MMC read length')
   if not self.media.info['read_only'] or not 0<=argument<argument+read_length//512<=self.media.size//512:raise RuntimeError('MMC sector read outside immutable media')
   count=getattr(self,'block_count',0)
   if command==18 and count and count!=read_length//512:raise RuntimeError('MMC programmed block count/read length mismatch')
   if hasattr(self,'storage'):payload=self.storage.read(argument,read_length)
   else:
    with self.media.open('rb') as stream:stream.seek(argument*512);payload=stream.read(read_length)
   if len(payload)!=read_length:raise RuntimeError('Truncated MMC backing sector')
   return dict(completion=0x40,response=[0x900,0,0,0],next_state='data',latency_ns=10000,payload=payload,multi_read=command==18,auto_stop=command==18 and bool(count))
  if self.state=='transfer' and command in (24,25) and hasattr(self,'storage'):
   self.storage.bounds(argument,read_length)
   if command==24 and read_length!=512:raise RuntimeError('CMD24 requires one512-byte block')
   count=getattr(self,'block_count',0)
   if command==25 and count and count!=read_length//512:raise RuntimeError('MMC write count/length mismatch')
   return dict(completion=0x40,response=[0x900,0,0,0],next_state='receive',latency_ns=10000,write_request=dict(sector=argument,bytes=read_length,command=command),multi_write=command==25,auto_stop=command==25 and bool(count))
  if self.state=='transfer' and command==6 and hasattr(self,'ext_csd'):
   access=(argument>>24)&3;index=(argument>>16)&255;value=(argument>>8)&255
   if argument>>26 or argument&255 or access!=3 or index not in (179,183,185):raise RuntimeError('Unsupported virtual MMC SWITCH field/access')
   if value not in ({179:(0,),183:(0,1,2),185:(0,1)}[index]):raise RuntimeError('Unsupported virtual MMC SWITCH value')
   return dict(completion=0x40,response=[0x900,0,0,0],next_state='program',latency_ns=10000,busy_ns=100000,busy_next_state='transfer',switch_index=index,switch_value=value)
  if self.state=='transfer' and command==8 and hasattr(self,'ext_csd'):
   return dict(completion=0x40,response=[0x900,0,0,0],next_state=self.state,latency_ns=10000,payload=bytes(self.ext_csd))
  raise RuntimeError('Unimplemented virtual MMC identification command '+str(command)+' in '+self.state)
 def complete(self,pending):
  if 'set_block_count' in pending:self.block_count=pending['set_block_count']
  if 'multi_write' in pending:self.multi_write=pending['multi_write'];self.auto_stop=pending['auto_stop'];self.block_count=0
  if 'multi_read' in pending:self.multi_read=pending['multi_read'];self.auto_stop=pending['auto_stop'];self.block_count=0
  if pending['command'] in (0,12):self.block_count=0;self.multi_read=False;self.multi_write=False;self.auto_stop=False
  if 'next_rca' in pending:self.rca=pending['next_rca']
  if not pending.get('preserve_state'):self.state=pending['next_state']
  self.record['state']=self.state
  if pending['command']==0:self.ready_at=self.clock()+1000000;self.record['ready_at']=self.ready_at

 def finish_busy(self,pending):
  if 'switch_index' in pending:self.ext_csd[pending['switch_index']]=pending['switch_value']
  self.state=pending.get('busy_next_state',self.state);self.record['state']=self.state
  self.record['bus_width']=self.ext_csd[183] if hasattr(self,'ext_csd') else 0
  self.record['hs_timing']=self.ext_csd[185] if hasattr(self,'ext_csd') else 0

 def finish_read(self):
  if self.state=='data' and (not getattr(self,'multi_read',False) or getattr(self,'auto_stop',False)):self.state='transfer';self.record['state']=self.state
