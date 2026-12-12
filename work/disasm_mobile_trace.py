import json,sys
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-storage-probe.json').read_text());pe=pefile.PE('outputs/extracted/lumia520-efiesp/Windows/System32/Boot/mobilestartup.efi');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for t in p['mobile_trace'][:175]:
 pc=int(t['pc'],16);rva=pc-0x5f9000
 print('BLOCK',hex(rva),t['r0'],'LR',hex(int(t['lr'],16)-0x5f9000))
 for i in cs.disasm(pe.get_data(rva,t['size']),rva):print(' ',hex(i.address),i.mnemonic,i.op_str)
