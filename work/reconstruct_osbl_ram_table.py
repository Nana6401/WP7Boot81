"""Run original OSBL RAM-table constructor with captured bank/header inputs.
Output is derived under modeled allocation/stage conditions, NOT a live table dump.
"""
from pathlib import Path
import sys,json,struct,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import *
code=(root/'work/device-partitions/1.img').read_bytes()[40:]
evidence=json.loads((root/'outputs/bootloader/live-capture/physical-ram-banks.json').read_text())
u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.mem_map(0,0x200000)
u.mem_map(0x4500000,0x200000)
u.mem_write(0x4500000,code)
u.mem_write(0,bytes.fromhex(evidence['boot_info_header_hex']))
banks=evidence['banks']
bank_pointer=int(evidence['source_pointer'],16)
u.mem_write(0x45bb99c,struct.pack('<II',len(banks),bank_pointer))
u.mem_write(bank_pointer,bytes.fromhex(evidence['source_hex']))
table=0x108000
u.mem_write(0x45bc714,b'\0') # Constructor-enabled normal-stage model, unlike current DLOAD state.
u.reg_write(UC_ARM_REG_SP,0x46f0000)
u.reg_write(UC_ARM_REG_LR,0x180000)
hooks=[]
def ret(value):
    u.reg_write(UC_ARM_REG_R0,value)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
def hook(uc,address,size,data):
    if address==0x450d144:
        item=u.reg_read(UC_ARM_REG_R0);requested=u.reg_read(UC_ARM_REG_R1)
        assert (item,requested)==(402,1812),(item,requested)
        hooks.append(dict(service='SMEM allocation',item=item,requested=requested,modeled_pointer=hex(table)))
        ret(table)
    elif address==0x45037ec:
        hooks.append(dict(service='RAM-bank getter',source='Captured live count, pointer and records'))
        ret(0x45bb99c)
u.hook_add(UC_HOOK_CODE,hook)
u.emu_start(0x45045b8,0x180000,count=1000000)
assert u.reg_read(UC_ARM_REG_PC)==0x180000,'Constructor did not return'
assert u.reg_read(UC_ARM_REG_R0)==0,'Constructor failed'
data=bytes(u.mem_read(table,1816))
magic1,magic2,version,reserved,count=struct.unpack_from('<5I',data)
assert (magic1,magic2)==(0x9da5e0a8,0xaf9ec4e2) and count<=32
regions=[]
for index in range(count):
    name,start,size,attr,category,domain,kind,*unused=struct.unpack_from('<16s10I',data,20+index*56)
    regions.append(dict(name=name.split(b'\0')[0].decode('ascii','replace'),start=hex(start),bytes=size,
                        attribute=attr,category=category,domain=domain,type=kind,allocation_approved=False))
out=root/'outputs/bootloader/analysis'
(out/'derived-osbl-ram-table.bin').write_bytes(data)
report=dict(kind='Derived from original OSBL constructor, not captured live SMEM',
            constructor='0x045045b8',inputs='Live DLOAD bank records and low-memory header',
            model_changes=['Constructor enabled in isolated normal-stage model','SMEM allocation supplied by local emulation buffer'],
            bank_getter_uses_live_records=True,version=version,count=count,regions=regions,hooks=hooks,
            sha256=hashlib.sha256(data).hexdigest(),phone_written=False,efi_allocation_plan_validated=False)
(out/'derived-osbl-ram-table.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
