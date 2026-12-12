import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/DALConfig.dll');b=p.get_memory_mapped_image()
for start,length in [(0x1d1c,0x90),(0x1700,0x80),(0x1188,0xa0)]:
 print('start',hex(start))
 for a in range(start,start+length,16):print(hex(a),' '.join(hex(x) for x in struct.unpack_from('<4I',b,a)),repr(b[a:a+16]))
