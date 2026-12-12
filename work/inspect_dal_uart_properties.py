import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/DALConfig.dll');b=p.get_memory_mapped_image()
for value in [0x02000081,0x02000082]:
 start=0
 while True:
  at=b.find(struct.pack('<I',value),start)
  if at<0:break
  print(hex(value),'RVA',hex(at),'words',[(hex(x),hex(struct.unpack_from('<I',b,x)[0])) for x in range(at-16,at+48,4)]);start=at+4
print('head',b[0x1000:0x1100].hex())
