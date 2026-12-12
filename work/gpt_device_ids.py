import struct,uuid
from pathlib import Path
with Path('work/python/lumia520.img').open('rb') as f:
 f.seek(512);h=f.read(512);disk=uuid.UUID(bytes_le=h[56:72]);print('disk',disk)
 lba=struct.unpack_from('<Q',h,72)[0];count,stride=struct.unpack_from('<II',h,80)
 for i in range(count):
  f.seek(lba*512+i*stride);e=f.read(stride)
  if e[:16]==bytes(16):continue
  print(i+1,e[56:128].decode('utf-16-le').rstrip('\0'),uuid.UUID(bytes_le=e[16:32]))
