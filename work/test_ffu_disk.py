from pathlib import Path
import sys,json,struct,zlib,hashlib
sys.path.insert(0,'work');from ffu_disk import FfuDisk
root=Path.cwd();ffu=next((root/'outputs/firmware-backups').glob('*.ffu'));d=FfuDisk(ffu);assert d.size==7759462400
with d.open() as f:
 f.seek(512);h=f.read(512);assert h[:8]==b'EFI PART';count,size=struct.unpack_from('<II',h,80);table_lba=struct.unpack_from('<Q',h,72)[0];f.seek(table_lba*512);entries=f.read(count*size);assert zlib.crc32(entries)==struct.unpack_from('<I',h,88)[0]
 parts={}
 for i in range(count):
  e=entries[i*size:(i+1)*size]
  if e[:16]==bytes(16):continue
  name=e[56:128].decode('utf-16le').split('\0')[0];a,b=struct.unpack_from('<QQ',e,32);parts[name]=(a*512,(b-a+1)*512)
 tests=[]
 for name,path in [('EFIESP','work/lumia520-partitions/20.EFIESP.fat'),('PLAT','work/lumia520-partitions/19.PLAT.img'),('SBL1','work/lumia520-partitions/3.SBL1.img'),('UEFI','work/lumia520-partitions/6.UEFI.img')]:
  start,n=parts[name];expected=Path(path).read_bytes();assert len(expected)==n;f.seek(start);actual=f.read(n);assert actual==expected;tests.append(dict(partition=name,bytes=n,sha256=hashlib.sha256(actual).hexdigest()))
 f.seek(d.size);assert f.read(1)==b''
 gap=next(i for i in range(1000,d.size//d.block) if i not in d.mapping);f.seek(gap*d.block);assert f.read(4096)==bytes(4096)
with d.open() as f:
 for n in [-1,65*1024*1024]:
  try:f.read(n);raise AssertionError('Unbounded/oversized read accepted')
  except ValueError:pass
try:d.open('wb');raise AssertionError('Writable disk accepted')
except ValueError:pass
Path('outputs/verification/ffu-direct-reader-tests.json').write_text(json.dumps(dict(passed=True,scope='Known donor FFU variant; exact retained-partition comparison and GPT checks, not arbitrary FFU-format support',configuration=d.info,partitions=tests,checks=['Final GPT CRC','Partition-array CRC','Unwritten hole reads zero','EOF and write rejection']),indent=2));print(json.dumps(dict(passed=True,configuration=d.info,matched_partitions=[x['partition'] for x in tests]),indent=2))
