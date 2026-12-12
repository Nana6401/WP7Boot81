"""Bounded MSM IOMMU v0 short-descriptor walker; no identity fallback or DMA.
Little-endian TTBR0/1 with TTBCR.N, 1MiB sections and4KiB pages. Domain0,
AP permissions and optional AFE are enforced. Long/large/supersections and
unmodeled control modes are rejected. Table reads/translated targets must be
backed declared ordinary RAM excluding MMIO. No page-table repair or transfer
completion is provided. Walks are uncached, so invalidation cannot expose stale
translations. Device-engine/DMA integration and hardware V2P requests are separate.
"""
import struct
class TranslationFault(RuntimeError):
 def __init__(self,kind,address,level):self.kind=kind;self.address=address;self.level=level;super().__init__('IOMMU '+kind+' at '+hex(address)+' level'+str(level))
class ShortTranslation:
 def __init__(self,u,registers):self.u=u;self.registers=registers;self.record=dict(scope=__doc__,walks=0,last_translation=None)
 def ordinary(self,address,size):
  if not 0<=address<address+size<=1<<32 or not any(a<=address and address+size<=b for a,b in getattr(self.u,'_native_restartable_ram_ranges',())):raise TranslationFault('outside_ordinary_ram',address,0)
  if any(address<b and a<address+size for a,b in getattr(self.u,'_checkpoint_mmio',{})):raise TranslationFault('mmio',address,0)
  cursor=address
  while cursor<address+size:
   region=next(((a,b,p) for a,b,p in self.u.mem_regions() if a<=cursor<=b),None)
   if region is None or region[2]&3!=3:raise TranslationFault('unbacked_ram',cursor,0)
   cursor=min(address+size,region[1]+1)
 def word(self,address):self.ordinary(address,4);return struct.unpack('<I',self.u.mem_read(address,4))[0]
 def tables(self):
  r=self.registers;n=r[0x18]
  if n&~7:raise RuntimeError('Unsupported IOMMU TTBCR controls/long descriptors')
  # TTBR low attributes are permitted; reserved bits7..(alignment-1) must be0.
  for off,alignment in ((0x10,14-n),)+(((0x14,14),) if n else ()):
   ttbr=r[off]
   if ttbr&(((1<<alignment)-1)&~0x7f):raise RuntimeError('Misaligned IOMMU TTBR')
   self.ordinary(ttbr&~((1<<alignment)-1),1<<alignment)
  return n
 def validate_enable(self,value):
  if value not in (1,3,5,7):raise RuntimeError('Unsupported active IOMMU SCTLR modes')
  self.tables()
 def translate(self,address,size=1,write=False,privileged=False):
  r=self.registers
  if not r[0]&1:raise RuntimeError('IOMMU context disabled; identity fallback forbidden')
  if type(address) is not int or type(size) is not int or not 1<=size<=4096 or not 0<=address<address+size<=1<<32 or address>>12!=(address+size-1)>>12:raise RuntimeError('IOMMU translation request span')
  n=self.tables();upper=bool(n and address>>(32-n));alignment=14 if upper else 14-n;ttbr=r[0x14 if upper else 0x10]&~((1<<alignment)-1)
  first=self.word(ttbr+((address>>20)&((1<<(12 if upper else 12-n))-1))*4);kind=first&3
  if kind==0:raise TranslationFault('translation',address,1)
  if (first>>5)&15:raise RuntimeError('Unsupported IOMMU nonzero descriptor domain')
  if kind in (2,3):
   if first&(1<<18):raise RuntimeError('Unsupported IOMMU supersection')
   physical=(first&0xfff00000)|(address&0xfffff);ap=((first>>10)&3)|((first>>13)&4);level=1
  elif kind==1:
   second=self.word((first&~1023)+((address>>12)&255)*4)
   if second&3==0:raise TranslationFault('translation',address,2)
   if second&3==1:raise RuntimeError('Unsupported IOMMU large page')
   physical=(second&~4095)|(address&4095);ap=((second>>4)&3)|((second>>7)&4);level=2
  if r[0]&4 and not ap&1:raise TranslationFault('access_flag',address,level)
  read_ok=ap in ((1,2,3,5,6,7) if privileged else (2,3,6,7));write_ok=ap in ((1,2,3) if privileged else (3,))
  if not (write_ok if write else read_ok):raise TranslationFault('permission',address,level)
  self.ordinary(physical,size);self.record['walks']+=1;self.record['last_translation']=dict(iova=address,physical=physical,size=size,write=bool(write),privileged=bool(privileged),ap=ap,level=level)
  return physical
