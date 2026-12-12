from pathlib import Path
import sys
sys.path.insert(0,'work/analysis-deps')
import pefile
from capstone import *
f=Path('outputs/extracted/lumia520-efiesp/Windows/System32/Boot/mobilestartup.efi');pe=pefile.PE(str(f));cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
# ResetSystem caller LR 0x5fbbf3, relocated image base 0x5f9000.
rva=0x2bf2
for i in cs.disasm(pe.get_data(0x2bc0,100),0x402bc0):print(hex(i.address),i.mnemonic,i.op_str)

