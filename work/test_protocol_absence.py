from pathlib import Path
p=Path('work/test_parent_disk_adapter.py');s=p.read_text().replace("'--no-report','--donor-storage'", "'--no-report','--console-input','--donor-storage'")
s=s.replace("report=dict(passed=True", '''# OpenProtocol absence behavior: optional unsupported interface is NULL.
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
report=dict(absent_protocol_returns_UNSUPPORTED=True,invalid_handle_rejected=True,passed=True''')
p.write_text(s)
