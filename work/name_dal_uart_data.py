import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/DALConfig.dll');b=p.get_memory_mapped_image()
for n in [0x523,0x52c,0x539,0x546,0x553,0x560]:
 at=0x1188+n;print(hex(n),b[at:at+70].split(b'\0')[0])
print('GPIO arr',[(hex(a),hex(struct.unpack_from('<I',b,a)[0])) for a in range(0x1710+0x6c,0x1710+0x6c+24,4)])
