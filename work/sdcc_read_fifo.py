"""Read-only16-word SDCC PIO FIFO. Data completes only as native reads drain it."""
class ReadFifo:
 def __init__(self):
  self.payload=None;self.position=0;self.armed=False
  self.record=dict(scope=__doc__,bytes_read=0,transfers_completed=0)
 def arm(self,value,length):
  if value&1:
   if value!=0x2003 or length!=512:raise RuntimeError('Unsupported SDCC PIO transfer geometry/direction')
   self.armed=True
  else:self.armed=False;self.payload=None;self.position=0
 def load(self,payload):
  if not self.armed or len(payload)!=512 or self.payload is not None:raise RuntimeError('SDCC payload without matching armed read')
  self.payload=bytes(payload);self.position=0
 def remaining(self):return 0 if self.payload is None else len(self.payload)-self.position
 def words(self):return min(16,self.remaining()//4)
 def status(self):
  if self.payload is None:return 0
  n=self.words()
  return (0x2000 if self.remaining() else 0)|(0x200000 if n else 0x80000)|(0x8000 if n>=8 else 0)|(0x20000 if n==16 else 0)
 def read_word(self):
  if self.remaining()<4:raise RuntimeError('SDCC PIO FIFO underrun')
  value=int.from_bytes(self.payload[self.position:self.position+4],'little');self.position+=4;self.record['bytes_read']+=4
  complete=not self.remaining()
  if complete:self.record['transfers_completed']+=1
  return value,complete
