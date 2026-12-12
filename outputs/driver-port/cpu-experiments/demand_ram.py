"""Demand backing for previously advertised ordinary RAM; never fabricate MMIO/fetch pages."""
from unicorn import UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED
class DemandRam:
 def __init__(self,ranges,max_bytes=512*1024*1024):
  self.ranges=tuple((start,start+length) for start,length in ranges);self.max_bytes=max_bytes;self.pages=set()
 def try_back(self,u,access,address,size):
  if access not in [UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED] or size<=0:return False
  first=address&~4095;last=(address+size-1)&~4095
  pages=list(range(first,last+4096,4096))
  if not all(any(a<=p and p+4096<=b for a,b in self.ranges) for p in pages):return False
  if (len(self.pages)+len(pages))*4096>self.max_bytes:return False
  for page in pages:
   if page in self.pages:return False
  for page in pages:u.mem_map(page,4096);self.pages.add(page)
  return True
