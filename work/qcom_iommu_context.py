"""MSM IOMMU v0 context controls with optional bounded translation backend.
Without a backend, translation enable is rejected. An attached backend validates
backed page tables and performs permission-checked walks. Hardware V2P commands
and device DMA remain unimplemented and rejected; no identity fallback.
"""
BASE=0x07400000
class IommuContext:
 def __init__(self):
  self.tlb={};self.registers={o:0 for o in (0,4,8,0x10,0x14,0x18,0x20,0x24,0x34,0x38,0x3c)}
  self.record=dict(scope=__doc__,invalidations=0,accesses=[])
 def access(self,offset,size,write=False,value=0):
  if size!=4 or offset&3:raise RuntimeError('Unsupported IOMMU context width')
  if offset==0x800 and write and value==0:
   self.tlb.clear();self.record['invalidations']+=1;result=0
  elif offset in self.registers:
   if write:
    if offset==0 and value&1:
     backend=getattr(self,'translation_backend',None)
     if backend is None:raise RuntimeError('IOMMU translation enable requires a translation backend')
     backend.validate_enable(value)
    if offset in (0x10,0x14,0x18) and self.registers[0]&1:raise RuntimeError('Active IOMMU table reconfiguration requires context disable')
    if offset==0x20:self.registers[offset]&=~value
    elif offset==0x24:self.registers[0x20]=value
    else:self.registers[offset]=value
   result=self.registers[offset]
  else:raise RuntimeError('Unsupported IOMMU context access '+hex(offset))
  self.record['accesses'].append(dict(offset=offset,write=write,value=value if write else result));del self.record['accesses'][:-128]
  return result
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
