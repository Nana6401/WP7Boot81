"""Bounded virtual firmware-initialized SMEM heap for qcsmem8930.
Static donor table: proc64/version128/header16/TOC8192 then8/4/200/32/4.
No peer, modem responses or channel-ready flags. Guest allocator owns dynamic
TOC entries and heap pointers; protocol versions are written by guest code.
This is an explicit virtual firmware profile, not measured Lumia contents.
"""
import struct
BASE=0x80000000
STATIC_END=0x21c8
class SmemHeap:
 def __init__(self,dynamic_bytes=0x100000-STATIC_END):
  if type(dynamic_bytes) is not int or dynamic_bytes<0 or dynamic_bytes%8 or STATIC_END+dynamic_bytes>0x100000:raise ValueError('SMEM quota')
  self.limit=STATIC_END+dynamic_bytes;self.data=bytearray(0x100000);self.allocations={};self.pending={};self.next_free=STATIC_END;self.remaining=dynamic_bytes
  struct.pack_into('<IIII',self.data,0xc0,1,STATIC_END,dynamic_bytes,0)
  self.record=dict(scope=__doc__,initialized=1,reads=0,writes=0,allocations={},peer_present=False,limit=self.limit)
 def word(self,off):return struct.unpack_from('<I',self.data,off)[0]
 def valid(self,off,size):
  if size not in (1,2,4,8) or not 0<=off<off+size<=len(self.data):raise RuntimeError('SMEM access range/width')
  if 0x40<=off and off+size<=0xd0:return
  if 0xd0<=off and off+size<=0xd0+426*16:return
  if 0x21a4<=off and off+size<=0x21c8:return # static spinlock/version metadata
  if any(a<=off and off+size<=a+n for a,n in self.allocations.values()):return
  raise RuntimeError('Unallocated/unsupported SMEM input '+hex(off))
 def read(self,u,off,size,data):
  self.valid(off,size);self.record['reads']+=1;return int.from_bytes(self.data[off:off+size],'little')
 def write(self,u,off,size,value,data):
  self.valid(off,size)
  if type(value) is not int or not 0<=value<1<<(8*size):raise RuntimeError('SMEM write value')
  if off in (0xc4,0xc8) and size==4:
   if off==0xc4:
    if value<self.next_free or value>self.limit or value%8:raise RuntimeError('SMEM free offset bounds')
    self.pending['free_offset']=value
   else:
    new=self.pending.get('free_offset',self.next_free)
    if value!=self.limit-new:raise RuntimeError('SMEM remaining accounting')
    self.pending['remaining']=value
  elif 0xd0<=off<0xd0+426*16 and size==4 and not off%4:
   item=(off-0xd0)//16;field=(off-0xd0)%16
   if item<=8 or item in self.allocations:raise RuntimeError('SMEM static/published allocation immutable')
   if field==4:
    if value!=self.next_free:raise RuntimeError('SMEM allocation start')
   elif field==8:
    start=self.word(0xd0+16*item+4)
    if not value or value%8 or start!=self.next_free or start+value>self.limit:raise RuntimeError('SMEM allocation bounds')
   elif field==0:
    start=self.word(off+4);length=self.word(off+8)
    if value!=1 or not length or start!=self.next_free or start+length!=self.pending.get('free_offset') or self.pending.get('remaining')!=self.limit-start-length:raise RuntimeError('SMEM incomplete allocation publication')
    self.allocations[item]=(start,length);self.next_free=start+length;self.remaining=self.limit-self.next_free;self.pending.clear();self.record['allocations'][str(item)]=dict(offset=start,size=length)
   else:raise RuntimeError('SMEM reserved TOC field')
  elif 0x40<=off and off+size<=0xc0:
   if off!=0x60 or size!=4:raise RuntimeError('SMEM remote version write')
  elif any(a<=off and off+size<=a+n for a,n in self.allocations.values()):pass
  elif 0x21a4<=off and off+size<=0x21c8:pass
  else:raise RuntimeError('SMEM read-only static metadata')
  self.data[off:off+size]=value.to_bytes(size,'little');self.record['writes']+=1
 def read_high(self,u,off,size,data):return self.read(u,off+4096,size,data)
 def write_high(self,u,off,size,value,data):return self.write(u,off+4096,size,value,data)
