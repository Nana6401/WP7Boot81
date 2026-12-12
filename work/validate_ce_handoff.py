"""Execute the original WP7 handoff under Unicorn with explicit service mocks.

This validates the final image copy/jump, not Lumia hardware or WP8 boot.
"""
from pathlib import Path
import sys, struct, json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

loader=(root/'outputs/device-backup/image3/emmcboot.mbn').read_bytes()[80:]
osdata=(root/'work/device-partitions/os-first64MiB.bin').read_bytes()
xip_offset=0xd37400
hdr_relative=struct.unpack_from('<I',osdata,xip_offset+0x48)[0]
virtual_first,virtual_last=struct.unpack_from('<II',osdata,xip_offset+hdr_relative+8)
size=virtual_last-virtual_first
physical=virtual_first-0x80000000+0x00200000
kernel=osdata[xip_offset:xip_offset+size]
assert len(kernel)==size and physical==0x700000

u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.mem_map(0,0x100000)
u.mem_write(0,loader)
u.mem_map(0x03900000,0x200000)
u.mem_map(0x02000000,0x500000)
u.mem_map(physical,0x500000)
source=0x02000000
context=0x03910000
metadata=0x03911000
config=0x03912000
args=0x03913000
hwargs=0x03914000
callbacks=0x03936360
def put(address,value): u.mem_write(address,struct.pack('<I',value))
def get(address): return struct.unpack('<I',u.mem_read(address,4))[0]
u.mem_write(source,kernel)
put(context,metadata); put(context+4,2)
put(context+0x28,source); put(context+0x2c,physical); put(context+0x30,size)
put(metadata+0x14,0x1234)
put(config+4,0)
# Recreate only callback addresses used by this function, as seen in original init.
put(callbacks+8,0xe7e1)
put(callbacks+0x10,0xe8f9)
put(callbacks+0x28,0xe8ed)
u.reg_write(UC_ARM_REG_SP,0x03aff000)
u.reg_write(UC_ARM_REG_R0,context)
u.reg_write(UC_ARM_REG_LR,0x000b010)
trace=[]; mocks=[]; kernel_steps=[]

def ret(value=None):
    if value is not None: u.reg_write(UC_ARM_REG_R0,value)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

def hook(uc,address,length,data):
    if address in (0x2d1a4,0x2d262,0xb010,physical,physical+0x1aee8): trace.append(hex(address))
    if address==0xe7e0:
        mocks.append('OEM/config getter'); ret(config)
    elif address==0xe8f8:
        kind=u.reg_read(UC_ARM_REG_R0)
        mocks.append(f'OEM argument lookup {kind}'); ret(args if kind==2 else hwargs if kind==9 else 0)
    elif address==0xe8ec:
        mocks.append('OEM hardware argument getter'); ret(0)
    elif address==0x2e84c:
        mocks.append('debug logger'); ret()
    elif address==0x33674:
        target=u.reg_read(UC_ARM_REG_R0); value=u.reg_read(UC_ARM_REG_R1)&255; n=u.reg_read(UC_ARM_REG_R2)
        u.mem_write(target,bytes([value])*n); ret(target)
    elif address==0x340a0:
        target=u.reg_read(UC_ARM_REG_R0); origin=u.reg_read(UC_ARM_REG_R1); n=u.reg_read(UC_ARM_REG_R2)
        assert target==physical and origin==source and n==size
        u.mem_write(target,bytes(u.mem_read(origin,n))); ret(target)
    elif address==physical:
        assert bytes(u.mem_read(physical,size))==kernel
        assert u.reg_read(UC_ARM_REG_R0)==physical
        kernel_steps.append(dict(pc=hex(address),instruction=bytes(u.mem_read(address,4)).hex()))
    elif address==physical+0x1aee8:
        # Stop after executing the actual kernel's first ARM branch.
        kernel_steps.append(dict(pc=hex(address)))
        u.emu_stop()

u.hook_add(UC_HOOK_CODE,hook)
u.emu_start(0x2d1a5,0,count=10000)
assert len(kernel_steps)==2, 'Did not reach expected kernel entry and branch target'
result=dict(scope='Original WP7 handoff only; explicit mocked OEM/log/memory services',
            entry=hex(physical),first_branch_target=hex(physical+0x1aee8),
            xip_virtual_base=hex(virtual_first),copied_bytes=size,trace=trace,
            kernel_steps=kernel_steps,mocks=mocks,passed=True,
            wp81_booted=False,physical_phone_tested=False)
(root/'outputs/bootloader/analysis/ce-handoff-validation.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
