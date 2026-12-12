from pathlib import Path
import sys,struct,json,hashlib
sys.path.insert(0,'work');from donor_acpi import build_donor_acpi,single_cpu_madt
from gicv2_model import GicV2
source=Path('outputs/extracted/lumia520-plat/ACPI/madt.acp');before=hashlib.sha256(source.read_bytes()).hexdigest();raw=source.read_bytes();new,topology=single_cpu_madt(raw)
assert len(raw)==148 and len(new)==108 and sum(new)%256==0 and topology['installed_interfaces']==[0] and topology['removed_interfaces']==[1]
assert topology['source_processors'][1]['parked_address']=='0x80302000'
assert new[44:84]==raw[44:84] and new[84:]==raw[124:]
b,facs,config=build_donor_acpi('outputs/extracted/lumia520-plat/ACPI',single_cpu=True);base=int(config['rsdp'],16)
for at in [0x100,0x200]+[int(t['address'],16)-base for t in config['tables']]:
 size=struct.unpack_from('<I',b,at+4)[0];assert sum(b[at:at+size])%256==0
assert sum(b[:20])%256==0 and sum(b[:36])%256==0
madt=next(t for t in config['tables'] if t['file']=='madt.acp');at=int(madt['address'],16)-base;assert b[at:at+108]==new and madt['source_sha256']==before
for count in [1,2,8]:
 g=GicV2(count);typer=g.access(g.DIST+4,4);assert ((typer>>5)&7)+1==count and typer&31==8
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
# Missing boot CPU must fail; never silently choose a different identity.
bad=bytearray(raw);struct.pack_into('<I',bad,44+4,7)
try:single_cpu_madt(bad)
except ValueError:pass
else:raise AssertionError('Unverified boot CPU accepted')
Path('outputs/verification/single-cpu-topology-controls.json').write_text(json.dumps(dict(passed=True,source_madt_unchanged=True,source_cpu1_mailbox='0x80302000',installed_cpu_interfaces=[0],removed_cpu_interfaces=[1],peripheral_records_unchanged=True,all_installed_checksums_passed=True,gic_cpu_counts_verified=[1,2,8],configuration=config),indent=2));print('Single-core MADT/GIC controls passed; donor source and peripheral records preserved')
