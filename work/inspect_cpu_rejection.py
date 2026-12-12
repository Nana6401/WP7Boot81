from pathlib import Path
import sys,json,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-debug-probe.json').read_text());base=int(p['kernel_entry']['image_base'],16);event=p['kernel_debug_events'][0];rva=(int(event['registers']['lr'],16)&~1)-base
k=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
print('bugcheck caller',hex(rva),'base',hex(base))
for i in cs.disasm(k.get_data(rva-96,128),rva-96):print(hex(i.address),i.mnemonic,i.op_str)
u=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll')
for offset in [0xf9b8,0xf9bc]:
 print('uartglobal',hex(offset),u.get_data(offset,48).hex())
 print([hex(x) for x in struct.unpack('<12I',u.get_data(offset,48))])
