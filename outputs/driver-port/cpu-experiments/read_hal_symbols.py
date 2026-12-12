from pathlib import Path
import struct,json,sys,uuid,hashlib
sys.path.insert(0,'work/analysis-deps');import pefile
b=Path('work/hal-donor.pdb').read_bytes();page,free,num,size,reserved,blockmap=struct.unpack_from('<6I',b,32);blocks=struct.unpack_from('<%dI'%((size+page-1)//page),b,blockmap*page);directory=b''.join(b[n*page:(n+1)*page] for n in blocks)[:size];count=struct.unpack_from('<I',directory)[0];sizes=struct.unpack_from('<%dI'%count,directory,4);cursor=4+4*count;streams=[]
for length in sizes:
 n=0 if length==0xffffffff else (length+page-1)//page;pages=struct.unpack_from('<%dI'%n,directory,cursor) if n else [];cursor+=4*n;streams.append(b''.join(b[x*page:(x+1)*page] for x in pages)[:length])
assert str(uuid.UUID(bytes_le=streams[1][12:28]))=='3d7464ce-1f09-48fa-9da1-07e457fb1073'
print('PDB ages',struct.unpack_from('<I',streams[1],8)[0],struct.unpack_from('<I',streams[3],8)[0]);assert struct.unpack_from('<I',streams[3],8)[0]==1
Path('outputs/driver-port/cpu-experiments/hal-symbol-provenance.json').write_text(json.dumps(dict(guid='3d7464ce-1f09-48fa-9da1-07e457fb1073',pe_age=1,pdb_info_age=struct.unpack_from('<I',streams[1],8)[0],dbi_age=struct.unpack_from('<I',streams[3],8)[0],sha256=hashlib.sha256(b).hexdigest(),url='https://msdl.microsoft.com/download/symbols/hal.pdb/3D7464CE1F0948FA9DA107E457FB10731/hal.pdb'),indent=2))
index=struct.unpack_from('<H',streams[3],20)[0];symbols=streams[index];p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');result=[];pos=0
while pos+4<=len(symbols):
 length,typ=struct.unpack_from('<HH',symbols,pos)
 if length<2:break
 data=symbols[pos+4:pos+2+length]
 if typ==0x110e and len(data)>10:
  flags,offset,section=struct.unpack_from('<IIH',data);name=data[10:].split(b'\0',1)[0].decode(errors='replace')
  if 1<=section<=len(p.sections):result.append(dict(rva=p.sections[section-1].VirtualAddress+offset,name=name))
 pos+=length+2
result.sort(key=lambda r:r['rva']);Path('outputs/driver-port/cpu-experiments/hal-public-symbols.json').write_text(json.dumps(result,indent=2));print('public symbols',len(result))
for r in result:
 if any(abs(r['rva']-target)<8 for target in [0xb2c0,0xb2f4,0xb318,0x1eaa0,0x1e960,0x130bc]):print(hex(r['rva']),r['name'])

