"""Read-only checkpoint RAM/MMU inspection without unpickling or executing CPUs."""
import json,zipfile,struct
from pathlib import Path
class CheckpointMemory:
 def __init__(self,path):
  self.path=Path(path);self.archive=zipfile.ZipFile(self.path)
  self.manifest=json.loads(self.archive.read('manifest.json'));self.cache={}
  self.cp=self.manifest['cpu_reference']['cp15']
 def mem_read(self,address,length):
  if not 0<=address<address+length<=1<<32:raise ValueError('Invalid physical read')
  for r in self.manifest['memory']:
   if r['start']<=address and address+length<=r['start']+r['size']:
    name=r['entry']
    if name not in self.cache:
     import hashlib
     data=self.archive.read(name)
     if len(data)!=r['size'] or hashlib.sha256(data).hexdigest()!=r['sha256']:raise ValueError('RAM integrity mismatch')
     self.cache[name]=data
    at=address-r['start'];return self.cache[name][at:at+length]
  raise ValueError('Physical read is outside captured RAM')
 def cpr_read(self,coproc,op1,crn,crm,op2,el,secure):
  names={(1,0,0):'SCTLR',(2,0,0):'TTBR0',(2,0,1):'TTBR1',(2,0,2):'TTBCR'}
  if (coproc,op1,el,secure)!=(15,0,0,False):raise ValueError('Unsupported diagnostic CP register')
  return self.cp[names[(crn,crm,op2)]]
 def read(self,address,length):
  from armv7_mmu import debug_read
  return debug_read(self,address,length)
 def word(self,address):return struct.unpack('<I',self.read(address,4))[0]
 def close(self):self.archive.close();self.cache.clear()
