from pathlib import Path
import sys
sys.path.insert(0,'work/analysis-deps');import pefile
for name in ['ntoskrnl.exe','hal.dll']:
 f=Path('outputs/extracted/lumia520-mainos/Windows/System32')/name
 pe=pefile.PE(str(f),fast_load=True)
 print(name,'base',hex(pe.OPTIONAL_HEADER.ImageBase),'entry',hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint),'size',hex(pe.OPTIONAL_HEADER.SizeOfImage))
