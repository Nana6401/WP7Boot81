import json,sys
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-mmu-probe.json').read_text());print(p['stop_reason'],p['winload_entry']);print('faults',p['faults'])
pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for t in p['winload_trace'][-100:]:
 rva=int(t['pc'],16)-0x681000
 print('BLOCK',hex(rva),'r0',t['r0'],'r4',t['r4'],'lr',hex(int(t['lr'],16)-0x681000))
 for i in cs.disasm(pe.get_data(rva,t['size']),rva):print(' ',hex(i.address),i.mnemonic,i.op_str)
