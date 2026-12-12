from pathlib import Path
import sys,json,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-driver-probe.json').read_text());print('entry',p['kernel_entry']);base=int(p['kernel_entry']['image_base'],16);pc=int(p['pc'],16);rva=pc-base;print('rva',hex(rva))
k=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
if 0<=rva<k.OPTIONAL_HEADER.SizeOfImage:
 for i in cs.disasm(k.get_data(rva-12,40),rva-12):print(hex(i.address),i.mnemonic,i.op_str)
u=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll')
print('uart sections',[(s.Name.decode(errors='replace').strip('\0'),hex(s.VirtualAddress),s.SizeOfRawData) for s in u.sections])
for s in u.sections:
 if not s.Characteristics&0x20000000:
  data=s.get_data();found=[]
  for i in range(0,len(data)-3,4):
   v=struct.unpack_from('<I',data,i)[0]
   if 0xa0000000<=v<0xb0000000 and v%4096==0:found.append((hex(s.VirtualAddress+i),hex(v)))
  print('mmio candidates',found[:30])
