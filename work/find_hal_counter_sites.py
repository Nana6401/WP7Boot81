import sys
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');sites=[]
for s in p.sections:
 if not s.Characteristics&0x20000000:continue
 b=s.get_data()
 for i in range(0,len(b)-3,2):
  x=b[i:i+4]
  if x[:2] in [b'\x19\xee',b'\x09\xee'] and x[2]==0x1d and x[3]&15==15:sites.append((hex(s.VirtualAddress+i),'read' if x[0]==0x19 else 'write',x[3]>>4))
print(sites)
