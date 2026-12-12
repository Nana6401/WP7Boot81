import sys
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');sites=[]
for s in p.sections:
 if s.Characteristics&0x20000000:
  b=s.get_data();sites.extend(s.VirtualAddress+i for i in range(0,len(b)-1,2) if b[i:i+2]==b'\x10\xbf')
print('HAL Thumb YIELD candidates',len(sites),[hex(x) for x in sites])
