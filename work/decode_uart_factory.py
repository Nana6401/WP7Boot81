import sys
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll')
for a in [0x4a14,0x4a2c,0x1e1c,0x1ea0]:
 data=p.get_data(a,160)
 print(hex(a),'utf16',data.decode('utf-16-le',errors='replace').split('\0')[0],'ascii',data.split(b'\0')[0])
