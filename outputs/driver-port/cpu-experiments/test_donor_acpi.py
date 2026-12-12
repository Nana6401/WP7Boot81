from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work');from donor_acpi import build_donor_acpi
b,facs,r=build_donor_acpi('outputs/extracted/lumia520-plat/ACPI');base=int(r['rsdp'],16)
assert sum(b[:20])%256==0 and sum(b[:36])%256==0
for at in [0x100,0x200]+[int(t['address'],16)-base for t in r['tables']]:
 size=struct.unpack_from('<I',b,at+4)[0];assert sum(b[at:at+size])%256==0
f=next(t for t in r['tables'] if t['file']=='facp.acp');offset=int(f['address'],16)-base
assert struct.unpack_from('<I',b,offset+36)[0]==int(r['facs_nvs'],16)
assert struct.unpack_from('<Q',b,offset+132)[0]==int(r['facs_nvs'],16)
dsdt=int(next(t for t in r['tables'] if t['file']=='dsdt.aml')['address'],16)
assert struct.unpack_from('<I',b,offset+40)[0]==dsdt and struct.unpack_from('<Q',b,offset+140)[0]==dsdt
assert facs[:4]==b'FACS' and len(facs)==64 and len(b)%4096==0
Path('outputs/driver-port/cpu-experiments/donor-acpi-builder-tests.json').write_text(json.dumps(dict(passed=True,checks=['RSDP legacy/extended checksums','All published table checksums','FADT 32/64-bit FACS pointers','NVS FACS and page bounds'],configuration=r),indent=2));print('ACPI handoff structure/checksum controls passed')
