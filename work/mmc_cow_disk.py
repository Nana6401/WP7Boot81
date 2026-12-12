"""Checkpointed sector overlay over an immutable FFU view; never writes base media."""
class CowDisk:
 def __init__(self,base,max_dirty_bytes=64*1024*1024):
  if not base.info['read_only'] or base.size%512:raise ValueError('COW base must be an immutable sector view')
  self.base=base;self.size=base.size;self.overlay={};self.max_dirty_bytes=max_dirty_bytes
  self.record=dict(scope=__doc__,dirty_sectors=0,dirty_bytes=0,write_calls=0,max_dirty_bytes=max_dirty_bytes,base_read_only=True)
 def bounds(self,sector,length):
  if not isinstance(sector,int) or not isinstance(length,int) or not 512<=length<=1048576 or length%512 or not 0<=sector<sector+length//512<=self.size//512:raise RuntimeError('COW sector transfer out of bounds/alignment')
 def read(self,sector,length):
  self.bounds(sector,length)
  with self.base.open('rb') as stream:stream.seek(sector*512);data=bytearray(stream.read(length))
  if len(data)!=length:raise RuntimeError('Truncated immutable base read')
  for n in range(length//512):
   value=self.overlay.get(sector+n)
   if value is not None:data[n*512:(n+1)*512]=value
  return bytes(data)
 def write(self,sector,data):
  self.bounds(sector,len(data));updates={sector+n:bytes(data[n*512:(n+1)*512]) for n in range(len(data)//512)}
  count=len(self.overlay)+sum(k not in self.overlay for k in updates)
  if count*512>self.max_dirty_bytes:raise RuntimeError('Checkpointed COW overlay dirty-byte bound reached')
  candidate=dict(self.overlay);candidate.update(updates);self.overlay=candidate;self.record.update(dirty_sectors=len(self.overlay),dirty_bytes=len(self.overlay)*512,write_calls=self.record['write_calls']+1)
