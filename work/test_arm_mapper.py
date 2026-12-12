from pathlib import Path
import sys,struct,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import *
import pefile
u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
with (root/'work/pe32_mapper.elf').open('rb') as stream:
    elf=ELFFile(stream)
    assert elf['e_machine']=='EM_ARM'
    segments=[s for s in elf.iter_segments() if s['p_type']=='PT_LOAD' and s['p_memsz']]
    low=min(s['p_vaddr'] for s in segments)&~4095
    high=(max(s['p_vaddr']+s['p_memsz'] for s in segments)+4095)&~4095
    u.mem_map(low,high-low)
    for s in segments: u.mem_write(s['p_vaddr'],s.data())
    entry=elf['e_entry']
raw=(root/'outputs/extracted/lumia520-efiesp/EFI/Boot/bootarm.efi').read_bytes()
pe=pefile.PE(data=raw)
size=pe.OPTIONAL_HEADER.SizeOfImage
src=0x02000000;dst=0x01000000;ram=0x03900000;sp=ram+0xf000;result=ram+0x100
u.mem_map(src,(len(raw)+4095)&~4095);u.mem_write(src,raw)
u.mem_map(dst,(size+4095)&~4095)
u.mem_map(ram,0x10000)
u.mem_map(0x10000,0x1000)
# AAPCS: arguments 5 and 6 on the stack, first four in R0-R3.
u.mem_write(sp,struct.pack('<II',dst,result))
for reg,value in [(UC_ARM_REG_R0,src),(UC_ARM_REG_R1,len(raw)),(UC_ARM_REG_R2,dst),
                  (UC_ARM_REG_R3,size),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:
    u.reg_write(reg,value)
u.emu_start(entry,0x10000,count=50000000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000,'ARM function did not return'
assert u.reg_read(UC_ARM_REG_R0)==0,'ARM mapper returned an error'
values=struct.unpack('<5I',u.mem_read(result,20))
assert values==(size,0x10000000,dst+0x11511,5037,10),values
mapped=bytes(u.mem_read(dst,size))
(root/'work/bootarm-mapped.bin').write_bytes(mapped)
# Compare the actual ARM build against the independently validated host build.
import ctypes
class Result(ctypes.Structure): _fields_=[('v',ctypes.c_uint32*5)]
lib=ctypes.CDLL(str(root/'work/pe32_host_minimal.dll'))
fn=lib.map_image;fn.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.POINTER(Result)]
s=ctypes.create_string_buffer(raw);d=ctypes.create_string_buffer(size);r=Result()
assert fn(s,len(raw),d,size,dst,ctypes.byref(r))==0
assert mapped==d.raw
report=dict(passed=True,architecture='ARMv7-A Thumb build executed by Unicorn',
            mapped_bytes=size,efi_entry=hex(values[2]),highlow_relocations=values[3],
            thumb_mov32_relocations=values[4],matches_validated_host_output=True,
            limitation='Image mapping only. No EFI services supplied; WP8.1 not booted.')
(root/'outputs/bootloader/analysis/arm-mapper-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
