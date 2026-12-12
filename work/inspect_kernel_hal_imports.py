import sys
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for d in p.DIRECTORY_ENTRY_IMPORT:
 if d.dll.lower()==b'hal.dll':print([(x.name.decode() if x.name else x.ordinal,hex(x.address-p.OPTIONAL_HEADER.ImageBase)) for x in d.imports if x.name and b'Init' in x.name])
