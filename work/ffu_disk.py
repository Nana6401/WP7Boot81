"""Read-only disk view for the project's verified legacy single-store FFU variant.
Layout mapping follows the retained t0x0 MIT converter; no reconstructed disk is written.
"""
from pathlib import Path
from types import SimpleNamespace
import io,struct,zlib
class FfuDisk:
 def __init__(self,path):
  self.path=Path(path);self.mapping={}
  with self.path.open('rb') as f:
   def exact(n):
    b=f.read(n)
    if len(b)!=n:raise ValueError('Truncated FFU metadata')
    return b
   cb,sig,kib,alg,cat,hashes=struct.unpack('<I12s4I',exact(32))
   if cb!=32 or sig!=b'SignedImage ' or not 1<=kib<=16384:raise ValueError('Unsupported FFU security header')
   chunk=kib*1024
   def align_next():
    if f.tell()%chunk==0:raise ValueError('Aligned header variant requires an independent format audit')
    f.seek((f.tell()//chunk+1)*chunk)
   f.seek(cat+hashes,1);align_next();cb,sig,manifest,imgchunk=struct.unpack('<I12s2I',exact(24))
   if cb!=24 or sig!=b'ImageFlash  ':raise ValueError('Unsupported FFU image header')
   f.seek(manifest,1);align_next();store=struct.unpack('<I4H192s11I',exact(248))
   block,count,desc_len,validate_count,validate_len,initial,initial_n,flash,flash_n,final,final_n=store[-11:]
   if block!=chunk or not 1<=count<=1000000:raise ValueError('Unsupported FFU block/store layout')
   self.block=block;f.seek(validate_len,1);desc_start=f.tell();entries=[];payload_blocks=0;total_blocks=1
   for index in range(count):
    locations,n,method,dest=struct.unpack('<4I',exact(16))
    if locations>1024 or n>1000000:raise ValueError('Invalid FFU descriptor')
    loc=[(method,dest)] if locations else []
    for _ in range(max(0,locations-1)):loc.append(struct.unpack('<2I',exact(8)))
    if any(method not in [0,2] for method,dest in loc):raise ValueError('Unsupported FFU disk access method')
    for method,dest in loc:total_blocks=max(total_blocks,dest+n if method==0 else dest+1)
    entries.append((index,n,loc,payload_blocks));payload_blocks+=n
   if f.tell()>desc_start+desc_len:raise ValueError('FFU descriptors exceed declared size')
   payload_start=((desc_start+desc_len)//chunk+1)*chunk
   if payload_start+payload_blocks*block>self.path.stat().st_size:raise ValueError('FFU payload exceeds file')
   gpt_headers=0
   for index,n,loc,offset in entries:
    if not final<=index<final+final_n:continue
    f.seek(payload_start+offset*block);data=exact(n*block)
    for pos in range(0,len(data)-92+1,512):
     if data[pos:pos+8]!=b'EFI PART':continue
     size=struct.unpack_from('<I',data,pos+12)[0];my,alt=struct.unpack_from('<QQ',data,pos+24)
     if size!=92 or min(my,alt)!=1 or max(my,alt)>=2**40:continue
     header=bytearray(data[pos:pos+size]);expected=struct.unpack_from('<I',header,16)[0];struct.pack_into('<I',header,16,0)
     if zlib.crc32(header)!=expected:raise ValueError('Final GPT header CRC mismatch')
     total_blocks=max(total_blocks,((max(my,alt)+1)*512+block-1)//block);gpt_headers+=1
   if not gpt_headers:raise ValueError('No verified final GPT header to establish disk length')
   for index,n,loc,offset in entries:
    if initial<=index<initial+initial_n:continue
    for method,dest in loc:
     start=dest if method==0 else total_blocks-max(dest,n)
     if start<0 or start+n>total_blocks:raise ValueError('FFU location exceeds disk')
     for j in range(n):self.mapping[start+j]=payload_start+(offset+j)*block
   self.size=total_blocks*block;self.info=dict(source=str(self.path),logical_disk_bytes=self.size,mapped_blocks=len(self.mapping),block_bytes=block,read_only=True,materialized_disk_bytes=0)
 def open(self,mode='rb'):
  if mode!='rb':raise ValueError('FFU disk is read-only')
  return FfuReader(self)
 def stat(self):return SimpleNamespace(st_size=self.size)
class FfuReader(io.RawIOBase):
 def __init__(self,disk):super().__init__();self.disk=disk;self.file=disk.path.open('rb');self.pos=0
 def readable(self):return True
 def seekable(self):return True
 def writable(self):return False
 def tell(self):return self.pos
 def seek(self,offset,whence=0):
  self._checkClosed();target=offset if whence==0 else self.pos+offset if whence==1 else self.disk.size+offset if whence==2 else -1
  if target<0:raise ValueError('Invalid disk seek')
  self.pos=target;return target
 def read(self,size=-1):
  self._checkClosed()
  if size<0 or size>64*1024*1024:raise ValueError('FFU view requires explicit reads of at most 64 MiB')
  size=min(size,max(0,self.disk.size-self.pos));out=bytearray(size);done=0
  while done<size:
   index,within=divmod(self.pos,self.disk.block);n=min(size-done,self.disk.block-within);source=self.disk.mapping.get(index)
   if source is not None:
    self.file.seek(source+within);b=self.file.read(n)
    if len(b)!=n:raise ValueError('Truncated FFU payload read')
    out[done:done+n]=b
   done+=n;self.pos+=n
  return bytes(out)
 def close(self):
  if not self.closed:self.file.close()
  super().close()
