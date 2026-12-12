"""Read bounded CodeView struct fields from the verified donor public PDB."""
import struct,json,hashlib,uuid
from pathlib import Path
b=Path('work/ntoskrnl-donor.pdb').read_bytes()
assert hashlib.sha256(b).hexdigest()=='f539f683b0028f2404258216799da6c57e03814b197e2529a568470bdfe973cf'
page,_,_,size,_,blockmap=struct.unpack_from('<6I',b,32);blocks=struct.unpack_from('<%dI'%((size+page-1)//page),b,blockmap*page);directory=b''.join(b[n*page:(n+1)*page] for n in blocks)[:size];count=struct.unpack_from('<I',directory)[0];sizes=struct.unpack_from('<%dI'%count,directory,4);cursor=4+4*count;streams=[]
for length in sizes:
 n=0 if length==0xffffffff else (length+page-1)//page;pages=struct.unpack_from('<%dI'%n,directory,cursor) if n else [];cursor+=4*n;streams.append(b''.join(b[x*page:(x+1)*page] for x in pages)[:length])
assert str(uuid.UUID(bytes_le=streams[1][12:28]))=='127646cc-11a2-48b2-b7fc-c8f8c44c4c28'
t=streams[2];version,header,first,last,nbytes=struct.unpack_from('<5I',t);pos=header;types={}
for index in range(first,last):
 length,kind=struct.unpack_from('<HH',t,pos);types[index]=(kind,t[pos+4:pos+length+2]);pos+=length+2
assert pos==header+nbytes
def number(data,pos):
 value=struct.unpack_from('<H',data,pos)[0];pos+=2
 if value<0x8000:return value,pos
 fmt={0x8000:'b',0x8001:'h',0x8002:'H',0x8003:'i',0x8004:'I',0x8009:'q',0x800a:'Q'}[value]
 return struct.unpack_from('<'+fmt,data,pos)[0],pos+struct.calcsize(fmt)
def name(data,pos):
 end=data.index(0,pos);return data[pos:end].decode(errors='replace'),end+1
def fields(index,seen=None):
 seen=set() if seen is None else seen
 if index in seen:raise ValueError('Cyclic field list')
 seen.add(index);kind,data=types[index];assert kind==0x1203;pos=0;result=[]
 while pos<len(data):
  if data[pos]>=0xf0:pos+=data[pos]&15;continue
  leaf=struct.unpack_from('<H',data,pos)[0];pos+=2
  if leaf==0x150d:
   attr,typ=struct.unpack_from('<HI',data,pos);pos+=6;offset,pos=number(data,pos);n,pos=name(data,pos);result.append(dict(name=n,offset=offset,type_index=hex(typ)))
  elif leaf==0x1404:
   target=struct.unpack_from('<I',data,pos+2)[0];pos+=6;result.extend(fields(target,seen))
  else:raise ValueError('Unsupported field-list leaf '+hex(leaf))
 return result
names={}
for index,(kind,data) in types.items():
 if kind not in (0x1504,0x1505):continue
 count,props,fi,derived,vshape=struct.unpack_from('<HHIII',data);size,at=number(data,16);n,_=name(data,at)
 if fi and not props&0x80:names[n]=dict(size=size,type_index=hex(index),field_list=fi)
selected=['_KTHREAD','_ETHREAD','_EPROCESS','_KPROCESS','_KWAIT_BLOCK','_DISPATCHER_HEADER','_KSWITCH_FRAME','_KARM_EXCEPTION_FRAME','_KPCR','_KPRCB']
result={}
for n in selected:
 if n not in names:continue
 item=dict(names[n]);item['fields']=fields(item.pop('field_list'));result[n]=item
out=Path('outputs/verification/kernel-thread-types-20261119.json');assert not out.exists();out.write_text(json.dumps(dict(source_pdb_sha256=hashlib.sha256(b).hexdigest(),types=result),indent=2))
print('Type records',len(types),'selected',list(result))
for n,item in result.items():
 print(n,'size',hex(item['size']))
 print([(f['name'],hex(f['offset'])) for f in item['fields'] if any(s in f['name'] for s in ['Stack','Wait','State','Thread','Prcb','Fp','R11','Pc','Lr'])])
