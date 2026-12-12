from pathlib import Path
import struct
for p in Path('outputs/extracted/lumia520-plat/ACPI').iterdir():
 b=p.read_bytes();print(p.name,len(b),b[:4],sum(b)%256,b[:36].hex())
b=Path('outputs/extracted/lumia520-plat/ACPI/madt.acp').read_bytes();print('MADT',b[36:].hex())
