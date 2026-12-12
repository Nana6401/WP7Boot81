from pathlib import Path
import struct,json
signatures=[b'APIC',b'FACP',b'DSDT',b'SSDT',b'CSRT',b'DBG2',b'GTDT',b'SRAT',b'RSDT',b'XSDT',b'FACS',b'BGRT']
rows=[]
for path in Path('outputs/extracted/lumia520-uefi').rglob('*'):
 if not path.is_file():continue
 b=path.read_bytes()
 for sig in signatures:
  pos=0
  while True:
   at=b.find(sig,pos)
   if at<0:break
   pos=at+4
   if at+36>len(b):continue
   length=struct.unpack_from('<I',b,at+4)[0]
   if not 36<=length<=len(b)-at or length>0x100000:continue
   rows.append(dict(file=str(path),offset=hex(at),signature=sig.decode(),length=length,checksum_ok=sum(b[at:at+length])%256==0,oem=b[at+10:at+16].decode(errors='replace')))
Path('outputs/driver-port/cpu-experiments/donor-acpi-candidates.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
