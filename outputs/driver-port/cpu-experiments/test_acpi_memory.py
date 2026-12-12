import ctypes as C,json
from pathlib import Path
U=C.c_uint32
class D(C.Structure):_fields_=[('type',U),('pad',U)]+[(n,C.c_uint64) for n in ['physical','virtual','pages','attributes']]
class M(C.Structure):_fields_=[('descriptors',D*128),('count',U),('key',U),('exited',U)]
l=C.CDLL(str(Path('work/memory_host.dll').resolve()));l.map_init.argtypes=[C.POINTER(M),C.POINTER(D),U];l.allocate_pages.argtypes=[C.POINTER(M),U,U,U,C.POINTER(C.c_uint64)];l.release_pages.argtypes=[C.POINTER(M),C.c_uint64,U]
checks=[]
for kind in [9,10]:
 m=M();initial=D(7,0,0x100000,0,16,9);assert l.map_init(C.byref(m),C.byref(initial),1)==0;key=m.key;a=C.c_uint64(0x102000)
 assert l.allocate_pages(C.byref(m),2,kind,2,C.byref(a))==0 and m.key!=key
 assert [(d.type,d.physical,d.pages) for d in m.descriptors[:m.count]]==[(7,0x100000,2),(kind,0x102000,2),(7,0x104000,12)]
 assert all(not d.attributes&0x8000000000000000 for d in m.descriptors[:m.count])
 assert l.release_pages(C.byref(m),a.value,2)==0 and m.count==1 and m.descriptors[0].pages==16
 checks.append('ACPI type %d allocation, splitting, non-runtime attributes and coalesced release'%kind)
for kind in [0,7,8,11,12,13,14]:
 m=M();assert l.map_init(C.byref(m),C.byref(initial),1)==0;a=C.c_uint64(0x102000);assert l.allocate_pages(C.byref(m),2,kind,1,C.byref(a))&0xffffffff==0x80000003;assert m.count==1
checks.append('Previously unsupported non-ACPI memory types remain rejected')
Path('outputs/driver-port/cpu-experiments/acpi-memory-tests.json').write_text(json.dumps(dict(passed=True,checks=checks),indent=2));print('ACPI memory allocation/release controls passed')
