from pathlib import Path
import struct,sys
sys.path.insert(0,'work/analysis-deps');import pefile
b=Path('outputs/extracted/lumia520-plat/ACPI/csrt.acp').read_bytes()
for at in range(0,len(b)-3,4):
 v=struct.unpack_from('<I',b,at)[0]
 if v in [0x0200a000,0x02000000,6750000,0xc0100000]:print('CSRT',hex(at),hex(v),b[max(0,at-16):at+32].hex())
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HalExtQ8660Timers.dll');print('cell RVA',hex(struct.unpack('<I',p.get_data(0x1218,4))[0]-p.OPTIONAL_HEADER.ImageBase))
