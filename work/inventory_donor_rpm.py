import struct,json,hashlib,zlib
from pathlib import Path
from ffu_disk import FfuDisk
source=next(Path('outputs/firmware-backups').glob('*.ffu'));disk=FfuDisk(source);parts=[]
with disk.open() as f:
 f.seek(512);h=f.read(512);assert h[:8]==b'EFI PART';size=struct.unpack_from('<I',h,12)[0];copy=bytearray(h[:size]);expected=struct.unpack_from('<I',copy,16)[0];struct.pack_into('<I',copy,16,0);assert zlib.crc32(copy)==expected
 lba,count,stride=struct.unpack_from('<QII',h,72);assert count<=1024 and 128<=stride<=4096
 f.seek(lba*512);entries=f.read(count*stride);assert zlib.crc32(entries)==struct.unpack_from('<I',h,88)[0]
 for i in range(count):
  e=entries[i*stride:(i+1)*stride]
  if not any(e[:16]):continue
  name=e[56:128].decode('utf-16-le').rstrip('\0');start,end=struct.unpack_from('<QQ',e,32);record=dict(name=name,start_lba=start,bytes=(end-start+1)*512)
  if 'rpm' in name.lower():
   assert record['bytes']<=16*1024*1024;f.seek(start*512);data=f.read(record['bytes']);record.update(sha256=hashlib.sha256(data).hexdigest(),head_hex=data[:64].hex(),elf=data[:4]==b'\x7fELF')
  parts.append(record)
out=Path('outputs/verification/donor-rpm-inventory-20261119.json');assert not out.exists();out.write_text(json.dumps(dict(source=str(source),disk_view=disk.info,partitions=parts),indent=2));print(json.dumps(parts,indent=2))
