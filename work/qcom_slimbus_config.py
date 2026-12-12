"""Bounded SLIMbus configuration and interrupt-mask latches.
qcslimbus8930.sys RVA d282 sets manager210, helper ae90 sets410/610/1010.
Manager210 is MGR_INT_EN; PGD1010 is PGD_INT_EN_V1 in Linux slim-msm.h.
Manager/interface/PGD enable latches and standard framer clock fields are stored; message queues and status/ready results remain unsupported. No device enumeration, audio data, TX completion or peer responses are supplied.
"""
BASE=0x28080000
class SlimbusConfig:
 def __init__(self):self.registers={o:0 for o in (0,0x14,0x200,0x208,0x400,0x600,0x1000,0x210,0x410,0x610,0x1010)};self.record=dict(scope=__doc__,registers=self.registers,accesses=[])
 def access(self,offset,size,write=False,value=0):
  if getattr(self,'pgd',None) is not None and self.pgd.owns(offset):return self.pgd.access(offset,size,write,value)
  if offset==0x204:
   if write or size!=4 or any(self.registers[o]&1 for o in (0x200,0x400,0x600,0x1000)):raise RuntimeError('Active SLIMbus manager status requires a bus backend')
   self.record['disabled_status_reads']=self.record.get('disabled_status_reads',0)+1
   return 0 # Explicit virtual disabled/reset input, never a ready/completion signal.
  masks={0:1,0x14:0xfc0,0x208:0x10000,0x200:0xf,0x400:0xfff83,0x600:1,0x1000:1,0x210:0xff000000,0x410:0xb,0x610:3,0x1010:3}
  if size!=4 or offset not in masks or write and value&~masks[offset]:raise RuntimeError('Unmodeled SLIMbus operation '+hex(offset))
  if write:self.registers[offset]=value
  self.record['accesses'].append(dict(offset=offset,write=write,value=self.registers[offset]));del self.record['accesses'][:-128]
  return self.registers[offset]
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
 def read_high(self,u,offset,size,data):return self.access(offset+4096,size)
 def write_high(self,u,offset,size,value,data):self.access(offset+4096,size,True,value)
