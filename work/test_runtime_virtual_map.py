from pathlib import Path
import sys,struct,json,runpy,io,contextlib,zlib
sys.path.insert(0,'work')
from arm32_runtime_map import *
required=[dict(type=6,physical_start=0x3000000,pages=16),dict(type=5,physical_start=0x3010000,pages=1)]
def pack(items):return b''.join(struct.pack('<IIQQQQ',d['type'],0,d['physical_start'],d['physical_start']+0x10000000,d['pages'],RUNTIME|8) for d in items)
mapping=validate_runtime_map(pack(required),40,1,required)
assert convert_pointer(mapping,0x3010001)==0x13010001
for payload,stride,version,status in [(pack(required[:1]),40,1,0x80000011),(pack(required),39,1,0x80000002),(pack(required),40,2,0x80000002),(pack(required+required[:1]),40,1,0x80000002)]:
 try:validate_runtime_map(payload,stride,version,required)
 except RuntimeMapError as error:assert error.status==status
 else:raise AssertionError('Invalid map accepted')
sys.argv=['probe','--no-report','--phone-derived-map','--firmware-mmu','--console-input','--exit-boot-services','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):ctx=runpy.run_path('work/probe_efi_entry.py')
g=ctx['code'].__globals__;u=g['u'];state=g['map_state']
from unicorn.arm_const import *
def invoke(name,args):
 for r,v in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3],args):u.reg_write(r,v)
 u.reg_write(UC_ARM_REG_LR,0x1000001)
 address=next(a for a,n in g['services'].items() if n==name);g['code'](u,address,4,None)
 return u.reg_read(UC_ARM_REG_R0)
assert invoke('RuntimeServices.SetVirtualAddressMap',[40,40,1,0x3019000])==0x80000003
assert invoke('BootServices.ExitBootServices',[g['handle'],state.key])==0
required=[dict(type=state.descriptors[i].type,physical_start=state.descriptors[i].physical_start,pages=state.descriptors[i].pages) for i in range(state.count) if state.descriptors[i].attributes&RUNTIME]
payload=pack(required);u.mem_write(0x3019000,payload)
assert invoke('RuntimeServices.SetVirtualAddressMap',[len(payload),40,2,0x3019000])==0x80000002
assert g['runtime_virtual_map'] is None
assert invoke('RuntimeServices.SetVirtualAddressMap',[len(payload),40,1,0x3019000])==0
assert g['runtime_virtual_map'] is not None
for table,size in [(g['system'],72),(g['runtime'],80)]:
 data=bytearray(u.mem_read(table,size));crc=struct.unpack_from('<I',data,16)[0];struct.pack_into('<I',data,16,0)
 assert zlib.crc32(data)&0xffffffff==crc
for index,name in enumerate(g['runtime_names']):
 pointer=struct.unpack('<I',u.mem_read(g['runtime']+24+index*4,4))[0]
 assert g['services'][pointer]=='RuntimeServices.'+name
 if name in ('SetVirtualAddressMap','ConvertPointer'):assert pointer<0x10000000
 else:assert pointer>=0x10000000
assert struct.unpack('<I',u.mem_read(g['system']+56,4))[0]==g['runtime']+0x10000000
assert invoke('RuntimeServices.SetVirtualAddressMap',[len(payload),40,1,0x3019000])==0x80000003
report=dict(passed=True,invalid_and_incomplete_maps_rejected=True,Thumb_pointer_preserved=True,pre_exit_and_repeated_map_rejected=True,runtime_and_system_pointers_converted=True,physical_only_conversion_services_preserved=True,both_table_CRCs_valid=True,virtual_runtime_dispatch_aliases_registered=True,scope='Offline mapping metadata; not full post-kernel runtime validation')
Path('outputs/verification/runtime-virtual-map.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
