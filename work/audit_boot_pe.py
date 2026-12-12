"""Read-only PE header audit of the extracted WP8.1 boot applications."""
from pathlib import Path
import struct, hashlib, json

root = Path(__file__).resolve().parents[1]
files = list((root/'outputs/extracted/lumia520-efiesp').rglob('*.efi'))
files += list((root/'outputs/extracted/lumia520-mainos/Windows/system32/BOOT').glob('*.efi'))
records = []
for path in files:
    data = path.read_bytes()
    rec = dict(path=str(path.relative_to(root/'outputs')), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    try:
        if data[:2] != b'MZ':
            raise ValueError('not an MZ executable')
        pe = struct.unpack_from('<I', data, 0x3c)[0]
        if data[pe:pe+4] != b'PE\0\0':
            raise ValueError('not a PE executable')
        machine, sections = struct.unpack_from('<HH', data, pe+4)
        optsize = struct.unpack_from('<H', data, pe+20)[0]
        opt = pe+24
        magic = struct.unpack_from('<H', data, opt)[0]
        if magic != 0x10b:
            raise ValueError(f'expected PE32, found {magic:#x}')
        entry = struct.unpack_from('<I', data, opt+16)[0]
        imagebase = struct.unpack_from('<I', data, opt+28)[0]
        subsystem = struct.unpack_from('<H', data, opt+68)[0]
        rec.update(machine=hex(machine), subsystem=subsystem, entry_rva=hex(entry), preferred_image_base=hex(imagebase), sections=[])
        for i in range(sections):
            off = opt+optsize+i*40
            name = data[off:off+8].rstrip(b'\0').decode('ascii', errors='replace')
            vsize, rva, rawsize, rawptr = struct.unpack_from('<IIII', data, off+8)
            rec['sections'].append(dict(name=name, rva=hex(rva), virtual_size=vsize, raw_size=rawsize))
        reloc_rva, reloc_size = struct.unpack_from('<II', data, opt+96+5*8)
        rec['relocations'] = dict(rva=hex(reloc_rva), size=reloc_size)
    except (ValueError, struct.error) as error:
        rec['error'] = str(error)
    records.append(rec)
output = root/'outputs/bootloader/boot-pe-audit.json'
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(records, indent=2))
for rec in records:
    print(Path(rec['path']).name, rec.get('machine'), rec.get('subsystem'), rec.get('entry_rva'), rec.get('error', ''))
