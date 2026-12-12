import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from elftools.elf.elffile import ELFFile
import pefile
with open('work/debug_disabled.o','rb') as f:code=ELFFile(f).get_section_by_name('.text').data()
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
plan=dict(scope='Guest-RAM-only disabled hardware-debug initialization; zero per-CPU breakpoint/watchpoint counts. Not a complete NT debug-feature downgrade.',replacement=code.hex(),sites=[dict(rva=hex(rva),original=p.get_data(rva,len(code)).hex()) for rva in [0xe3c00,0xe3c20]])
Path('outputs/driver-port/cpu-experiments/debug-disabled-plan.json').write_text(json.dumps(plan,indent=2));print(plan)
