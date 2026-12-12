import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');d=p.OPTIONAL_HEADER.DATA_DIRECTORY[3];b=p.get_data(d.VirtualAddress,d.Size);starts=[struct.unpack_from('<I',b,i)[0]&~1 for i in range(0,len(b)-7,8)];start=max(x for x in starts if x<=0xfa3b8);print('function start',hex(start));lines=[]
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,0xfa440-start),start):lines.append(f'{i.address:x} {i.mnemonic} {i.op_str}')
Path('outputs/driver-port/cpu-experiments/kernel-scan-disassembly.txt').write_text('\n'.join(lines));print('\n'.join(lines))
