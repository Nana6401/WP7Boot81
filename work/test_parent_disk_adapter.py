from pathlib import Path
import sys,runpy,io,contextlib,struct,json,uuid
sys.argv=['probe','--no-report','--console-input','--donor-storage','--donor-disk','--whole-donor-disk','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):ctx=runpy.run_path('work/probe_efi_entry.py')
g=ctx['code'].__globals__;u=g['u'];root=Path.cwd()
media=bytes(u.mem_read(g['whole_media'],32));assert media[6]==0 and media[7]==1
assert struct.unpack_from('<Q',media,24)[0]==g['disk'].stat().st_size//512-1
parent=bytes(u.mem_read(g['whole_path'],24));assert parent[:4]==bytes([1,4,20,0]) and parent[20:]==b'\x7f\xff\x04\0'
for (handle,guid),pointer in g['protocol_registry'].items():
 if guid=='09576e91-6d3f-11d2-8e39-00a0c969723b' and handle!=g['whole_handle']:
  path=bytes(u.mem_read(pointer,66));assert path[:20]==parent[:20]
  assert path[20:24]==bytes([4,1,42,0]);assert path[62:]==b'\x7f\xff\x04\0'
from unicorn.arm_const import *
def invoke(lba,count=512,write=False):
 args=[g['whole_io'],1,lba&0xffffffff,lba>>32]
 for r,v in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3],args):u.reg_write(r,v)
 u.reg_write(UC_ARM_REG_SP,0x31f0000);u.reg_write(UC_ARM_REG_LR,0x1000001)
 u.mem_write(0x31f0000,struct.pack('<II',count,0x3019000))
 service='BlockIO.WriteBlocks' if write else 'BlockIO.ReadBlocks'
 address=next(a for a,n in g['services'].items() if n==service);g['code'](u,address,4,None)
 return u.reg_read(UC_ARM_REG_R0)
assert invoke(1)==0;data=bytes(u.mem_read(0x3019000,512));assert data[:8]==b'EFI PART'
assert uuid.UUID(bytes_le=data[56:72])==uuid.UUID('ae420040-13dd-41f2-ae7f-0dc35854c8d7')
assert invoke(g['disk'].stat().st_size//512)==0x80000002
assert invoke(1,write=True)==0x80000008
# OpenProtocol absence behavior: optional unsupported interface is NULL.
guid_pointer=0x3019800;interface=0x3019820
u.mem_write(guid_pointer,uuid.UUID('c88b0b6d-0dfc-49a7-9cb4-49074b4c3a78').bytes_le)
def open_protocol(device,attributes):
 for r,v in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3],[device,guid_pointer,interface,g['handle']]):u.reg_write(r,v)
 u.reg_write(UC_ARM_REG_SP,0x31f0000);u.reg_write(UC_ARM_REG_LR,0x1000001)
 u.mem_write(0x31f0000,struct.pack('<II',0,attributes))
 address=next(a for a,n in g['services'].items() if n=='BootServices.OpenProtocol')
 g['code'](u,address,4,None);return u.reg_read(UC_ARM_REG_R0)
u.mem_write(interface,struct.pack('<I',0xdeadbeef))
assert open_protocol(g['whole_handle'],2)==0x80000003
assert struct.unpack('<I',u.mem_read(interface,4))[0]==0
u.mem_write(interface,struct.pack('<I',0xdeadbeef))
assert open_protocol(g['whole_handle'],4)==0x80000003
assert struct.unpack('<I',u.mem_read(interface,4))[0]==0xdeadbeef
assert open_protocol(0xbad00000,2)==0x80000002
report=dict(absent_protocol_returns_UNSUPPORTED=True,invalid_handle_rejected=True,passed=True,whole_disk_read_only=True,GPT_header_and_disk_GUID_verified=True,parent_partition_paths_consistent=True,out_of_bounds_read_rejected=True,scope='PC-only file-backed block adapter')
(root/'outputs/verification/parent-disk-adapter.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
