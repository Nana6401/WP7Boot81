import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
for name in ['HAL.DLL','ntoskrnl.exe']:
 p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/'+name)
 for e in p.DIRECTORY_ENTRY_DEBUG:
  if e.struct.Type==2:print(name,e.entry)
