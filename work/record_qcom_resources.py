from pathlib import Path
import struct,json,hashlib
b=Path('outputs/extracted/lumia520-plat/ACPI/csrt.acp').read_bytes();banks=[struct.unpack_from('<Q',b,x)[0] for x in [0x3c,0x4c,0x54]];assert banks==[0x0200a000,0x0208a000,0x0209a000];assert struct.unpack_from('<I',b,0x70)[0]==6750000
Path('outputs/driver-port/cpu-experiments/qcom-timer-resource-proof.json').write_text(json.dumps(dict(source='outputs/extracted/lumia520-plat/ACPI/csrt.acp',sha256=hashlib.sha256(b).hexdigest(),timer_bases=[hex(x) for x in banks],shared_counter_hz=6750000,scope='Donor resource values, not measured Lumia 800 values'),indent=2))
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("dict(physical=hex(timer),pte='0x437',scope='Shareable Device/XN donor timer MMIO in emulator only')", "dict(physical_pages=[hex(x) for x in [0x02000000,0x02002000,0x0200a000,0x0208a000,0x0209a000]],pte='0x437',scope='Shareable Device/XN donor MMIO pages in emulator only')");p.write_text(s)
