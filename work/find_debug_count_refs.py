from pathlib import Path
import sys,json,re
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB);cs.skipdata=True;refs=[]
for s in p.sections:
 if not s.Characteristics&0x20000000:continue
 for address,size,mnemonic,operands in cs.disasm_lite(s.get_data(),s.VirtualAddress):
  if re.search(r'#0xa9[04]\b',operands):refs.append(dict(rva=hex(address),instruction=mnemonic+' '+operands))
Path('outputs/driver-port/cpu-experiments/debug-count-references.json').write_text(json.dumps(dict(scope='Linear executable-section disassembly candidates, may include embedded data; not complete control-flow proof',references=refs),indent=2));print(json.dumps(refs,indent=2))
