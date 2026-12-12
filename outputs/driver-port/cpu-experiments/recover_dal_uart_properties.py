from pathlib import Path
import sys,struct,json,hashlib
sys.path.insert(0,'work/analysis-deps');import pefile
path=Path('outputs/extracted/lumia800-xip/fs/Windows/DALConfig.dll');p=pefile.PE(str(path));b=p.get_memory_mapped_image();base=0x1080
length,names,strings,bytesoff,words,count=struct.unpack_from('<6I',b,base)
assert length==0xd58 and count==30
entries=[struct.unpack_from('<2I',b,base+24+i*8) for i in range(count)]
result=[]
for ident,offset in entries:
 if ident not in [0x02000081,0x02000082]:continue
 at=base+offset;records=[]
 while True:
  typ=struct.unpack_from('<I',b,at)[0]
  if typ==0xff00ff00:break
  assert typ in [2,0x14],(hex(ident),hex(at),hex(typ))
  _,name,value=struct.unpack_from('<3I',b,at);nameat=base+names+name;name=b[nameat:].split(b'\0',1)[0].decode();record=dict(rva=hex(at),type=hex(typ),name=name,value=hex(value))
  if typ==0x14:
   pos=base+words+value;record['raw_array_rva']=hex(pos);record['raw_first_eight_words']=[hex(x) for x in struct.unpack_from('<8I',b,pos)]
  records.append(record);at+=12
 result.append(dict(device_id=hex(ident),record_rva=hex(base+offset),properties=records))
report=dict(source=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scope='Recovered DAL property records; array encoding and physical pin mapping require independent verification. UART1DM has no GpioCfg in its own record. UART2DM GpioCfg must not be used for UART1DM.',records=result)
Path('outputs/driver-port/uart/dal-uart-properties.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

