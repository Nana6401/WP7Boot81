import struct
with open('work/python/lumia520.img','rb') as f:
 f.seek(512);h=f.read(512);lba,num,size=struct.unpack_from('<QII',h,72);f.seek(lba*512);data=f.read(num*size)
 for i in range(num):
  e=data[i*size:(i+1)*size]
  if e[:16]==bytes(16):continue
  a,b=struct.unpack_from('<QQ',e,32);print(i+1,e[56:128].decode('utf-16le').split('\0')[0],a*512,(b-a+1)*512)
