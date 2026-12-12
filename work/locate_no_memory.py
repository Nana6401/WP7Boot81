import json,sys
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-mmu-probe.json').read_text());trace=p['winload_trace'];pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
# First observed no-memory status, including preceding 30 blocks.
first=next((i for i,t in enumerate(trace) if t['r0']=='0xc0000017'),None);print('FIRST',first,'TOTAL',len(trace))
if first is not None:
 for t in trace[max(0,first-35):first+12]:
  rva=int(t['pc'],16)-0x681000;print('BLOCK',hex(rva),t)
  for ins in cs.disasm(pe.get_data(rva,t['size']),rva):print(hex(ins.address),ins.mnemonic,ins.op_str)
