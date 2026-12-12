import json,sys
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-disk-probe.json').read_text());print(p['faults'])
pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi')
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for i in cs.disasm(pe.get_data(0x10070,90),0x10070):print(hex(i.address),i.mnemonic,i.op_str)
