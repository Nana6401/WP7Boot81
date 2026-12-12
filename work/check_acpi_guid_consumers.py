import uuid
from pathlib import Path
for p in [Path('work/bootarm-mapped.bin'),Path('outputs/extracted/lumia520-mainos/Windows/System32/winload.efi')]:
 b=p.read_bytes()
 for name,guid in [('ACPI2','8868e871-e4f1-11d3-bc22-0080c73c8881'),('ACPI1','eb9d2d30-2d88-11d3-9a16-0090273fc14d')]:print(p.name,name,hex(b.find(uuid.UUID(guid).bytes_le)))
