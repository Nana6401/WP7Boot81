from pathlib import Path
import struct,sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
b=Path('work/l800_uart_wdm.obj').read_bytes();pos,count=struct.unpack_from('<II',b,8);strings=b[pos+count*18:];undefined=[];i=0
while i<count:
 s=b[pos+i*18:pos+(i+1)*18];zero,offset=struct.unpack_from('<II',s)
 name=strings[offset:].split(b'\0',1)[0].decode() if zero==0 else s[:8].split(b'\0',1)[0].decode()
 section=struct.unpack_from('<h',s,12)[0]
 if section==0 and s[16]==2:undefined.append(name)
 i+=1+s[17]
k=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');exports={e.name.decode():e.ordinal for e in k.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
imports=[x[6:] for x in undefined if x.startswith('__imp_')]+[x for x in undefined if x=='memcpy']
missing=[x for x in imports if x not in exports];assert not missing,missing
Path('work/nt-uart-ntoskrnl.def').write_text('LIBRARY ntoskrnl.exe\nEXPORTS\n'+''.join(' '+x+' @'+str(exports[x])+'\n' for x in imports))
Path('outputs/driver-port/nt-uart/import-contract.json').write_text(json.dumps(dict(imports=imports,all_present_in_donor=True,other_undefined=[x for x in undefined if not x.startswith('__imp_')]),indent=2))
print('imports',imports);print('other',[x for x in undefined if not x.startswith('__imp_')])
