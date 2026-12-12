"""Demand backing in bounded chunks of advertised ordinary RAM; never fabricate MMIO/fetch pages."""
from unicorn import UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED
class DemandRam:
 def __init__(self,ranges,max_bytes=512*1024*1024):
  self.ranges=tuple((start,start+length) for start,length in ranges);self.max_bytes=max_bytes;self.pages=set();self.mapping_calls=0
 def try_back(self,u,access,address,size):
  if access not in [UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED] or size<=0:return False
  first=address&~4095;last=(address+size+4095)&~4095
  region=next(((a,b) for a,b in self.ranges if a<=first and last<=b),None)
  if region is None:return False
  a,b=region;start=max(a,first&~0x1fffff);end=min(b,(first&~0x1fffff)+0x200000)
  for lo,hi,protection in u.mem_regions():
   if lo<=first<=hi:return False
   if hi<first:start=max(start,hi+1)
   elif lo>first:end=min(end,lo)
  if start>=end or (len(self.pages)*4096+end-start)>self.max_bytes:return False
  u.mem_map(start,end-start);self.pages.update(range(start,end,4096));self.mapping_calls+=1
  return True
