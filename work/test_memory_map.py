from pathlib import Path
import ctypes as C,struct,json
root=Path(__file__).resolve().parents[1]
lib=C.CDLL(str(root/'work/memory_host.dll'))
U=C.c_uint32
class Region(C.Structure):
    _fields_=[('name',C.c_char*17)]+[(n,U) for n in ['start','size','attribute','category','domain','type','apps_candidate']]
class Inventory(C.Structure):_fields_=[('version',U),('count',U),('regions',Region*32)]
class Descriptor(C.Structure):_fields_=[('type',U),('pad',U)]+[(n,C.c_uint64) for n in ['physical_start','virtual_start','pages','attributes']]
class Map(C.Structure):_fields_=[('descriptors',Descriptor*128),('count',U),('key',U),('exited',U)]
lib.capture.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
lib.parse.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(Inventory)]
lib.map_init.argtypes=[C.POINTER(Map),C.POINTER(Descriptor),U];lib.map_init.restype=U
lib.get_map.argtypes=[C.POINTER(Map),C.POINTER(U),C.c_void_p,C.POINTER(U),C.POINTER(U),C.POINTER(U)];lib.get_map.restype=U
lib.exit_map.argtypes=[C.POINTER(Map),U];lib.exit_map.restype=U
lib.allocate_pages.argtypes=[C.POINTER(Map),U,U,U,C.POINTER(C.c_uint64)];lib.allocate_pages.restype=U
lib.release_pages.argtypes=[C.POINTER(Map),C.c_uint64,U];lib.release_pages.restype=U

# Explicit synthetic source-format fixture. Not measured phone memory.
table=bytearray(1816)
struct.pack_into('<5I',table,0,0x9da5e0a8,0xaf9ec4e2,1,0,4)
for i,(name,start,size,attr,category,domain,kind) in enumerate([
    (b'APPS',0x00200000,0x01000000,1,1,1,5),
    (b'MODEM',0x02000000,0x01000000,1,1,2,1),
    (b'BOOT',0x03000000,0x00100000,1,1,1,2),
    (b'UNKNOWN',0x04000000,0x00100000,1,0xffff,1,5)]):
    struct.pack_into('<16s10I',table,20+i*56,name,start,size,attr,category,domain,kind,0,0,0,0)
window=bytearray(0x10000)
struct.pack_into('<4I',window,0x19f0,1,0x4000,1816,0)
window[0x4000:0x4000+1816]=table
source=C.create_string_buffer(bytes(window));snapshot=C.create_string_buffer(1816);inventory=Inventory()
assert lib.capture(source,len(window),snapshot,1816)==0
assert source.raw[:len(window)]==window,'Capture changed shared-memory input'
assert lib.parse(snapshot,1816,C.byref(inventory))==0
assert inventory.count==4
assert [r.apps_candidate for r in inventory.regions[:4]]==[1,0,0,0]
assert lib.capture(source,len(window),snapshot,1815)==1
bad=C.create_string_buffer(bytes(table))
struct.pack_into('<I',bad,16,33)
assert lib.parse(bad,1816,C.byref(inventory))==4
bad=C.create_string_buffer(bytes(table))
struct.pack_into('<II',bad,20+16,0xfffff000,0x2000)
assert lib.parse(bad,1816,C.byref(inventory))==4

# Immutable ownership plan for ABI tests, not physical-phone descriptors.
descs=(Descriptor*2)(Descriptor(0,0,0,0,256,0),Descriptor(7,0,0x100000,0,256,8))
m=Map();assert C.sizeof(Descriptor)==40
assert lib.map_init(C.byref(m),descs,2)==0
required,key,stride,version=U(0),U(0),U(0),U(0)
assert lib.get_map(C.byref(m),C.byref(required),None,C.byref(key),C.byref(stride),C.byref(version))==0x80000005
assert (required.value,stride.value,version.value)==(80,40,1)
buffer=C.create_string_buffer(required.value)
assert lib.get_map(C.byref(m),C.byref(required),buffer,C.byref(key),C.byref(stride),C.byref(version))==0
assert buffer.raw==bytes(descs)
assert lib.exit_map(C.byref(m),key.value+1)==0x80000002
assert lib.exit_map(C.byref(m),key.value)==0
assert lib.get_map(C.byref(m),C.byref(required),buffer,C.byref(key),C.byref(stride),C.byref(version))==0x80000003
bad_descs=(Descriptor*2)(descs[0],Descriptor(7,0,0x80000,0,256,8))
assert lib.map_init(C.byref(Map()),bad_descs,2)==0x80000002
bad_descs=(Descriptor*1)(Descriptor(7,0,0xfffff000,0,2,8))
assert lib.map_init(C.byref(Map()),bad_descs,1)==0x80000002
allocation_map=Map()
assert lib.map_init(C.byref(allocation_map),descs,2)==0
old_key=allocation_map.key
address=C.c_uint64(0x180000)
assert lib.allocate_pages(C.byref(allocation_map),2,2,2,C.byref(address))==0
assert address.value==0x180000 and allocation_map.key!=old_key
assert [(d.type,d.physical_start,d.pages) for d in allocation_map.descriptors[:allocation_map.count]]==[
    (0,0,256),(7,0x100000,128),(2,0x180000,2),(7,0x182000,126)]
assert lib.exit_map(C.byref(allocation_map),old_key)==0x80000002
address=C.c_uint64(0x17ffff)
assert lib.allocate_pages(C.byref(allocation_map),1,1,1,C.byref(address))==0
assert address.value==0x17f000
address=C.c_uint64(0)
assert lib.allocate_pages(C.byref(allocation_map),2,2,1,C.byref(address))==0x8000000e
assert sum(d.pages for d in allocation_map.descriptors[:allocation_map.count])==512
assert lib.release_pages(C.byref(allocation_map),0x180000,2)==0
assert lib.release_pages(C.byref(allocation_map),0x17f000,1)==0
assert allocation_map.count==2 and allocation_map.descriptors[1].pages==256
report=dict(passed=True,fixture='Synthetic legacy Qualcomm SMEM table; NOT captured from the phone',
            source_window_unchanged=True,unknown_and_boot_modem_not_free=True,
            format_and_overflow_rejections=True,descriptor_bytes=40,
            buffer_size_negotiation=True,exit_key_validation=True,
            overlapping_and_out_of_arm32_range_plans_rejected=True,
            live_phone_map_available=False,
            page_allocation_split_and_max_address_verified=True,map_key_updates_verified=True,
            page_release_and_coalescing_verified=True,
            limitation='Free ownership must be tracked by caller. No full firmware ExitBootServices or hardware allocation validation.')
(root/'outputs/bootloader/analysis/memory-map-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
