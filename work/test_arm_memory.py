from pathlib import Path
import sys,struct,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
with (root/'work/pe32_mapper.elf').open('rb') as file:
    elf=ELFFile(file)
    segments=[s for s in elf.iter_segments() if s['p_type']=='PT_LOAD' and s['p_memsz']]
    low=min(s['p_vaddr'] for s in segments)&~4095
    high=(max(s['p_vaddr']+s['p_memsz'] for s in segments)+4095)&~4095
    u.mem_map(low,high-low)
    for s in segments:u.mem_write(s['p_vaddr'],s.data())
    symbols={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
u.mem_map(0x10000,4096)
u.mem_map(0x2000000,0x100000)
u.mem_map(0x3900000,0x10000)
stack=0x390f000
def call(name,registers,stack_words=()):
    for i,reg in enumerate([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]):
        u.reg_write(reg,registers[i] if i<len(registers) else 0)
    if stack_words:u.mem_write(stack,struct.pack('<'+'I'*len(stack_words),*stack_words))
    u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,0x10001)
    u.emu_start(symbols[name],0x10000,count=5000000)
    assert u.reg_read(UC_ARM_REG_PC)==0x10000,name+' did not return'
    return u.reg_read(UC_ARM_REG_R0)
def put(address,value):u.mem_write(address,struct.pack('<I',value))
def get(address):return struct.unpack('<I',u.mem_read(address,4))[0]

# SMEM collector/parser executed as actual ARM machine code on a synthetic fixture.
window=0x2000000;snapshot=0x2010000;inventory=0x2011000
table=bytearray(1816)
struct.pack_into('<5I',table,0,0x9da5e0a8,0xaf9ec4e2,0,0,1)
struct.pack_into('<16s10I',table,20,b'APPS',0x200000,0x3c00000,1,6,1,5,0,0,0,0)
u.mem_write(window+0x19f0,struct.pack('<4I',1,0x4000,1816,0))
u.mem_write(window+0x4000,bytes(table))
before=bytes(u.mem_read(window,0x10000))
assert call('smem_ram_capture',[window,0x10000,snapshot,1816])==0
assert bytes(u.mem_read(snapshot,1816))==table
assert bytes(u.mem_read(window,0x10000))==before
assert call('smem_ram_parse',[snapshot,1816,inventory])==0
assert get(inventory+4)==1
assert get(inventory+8+44)==1 # ARM struct: 17-byte name, 3 pad bytes, seven u32 fields.
assert call('smem_ram_capture',[window,0x10000,snapshot,1815])==1

# C EFI API under ARM AAPCS, including aligned 64-bit argument registers.
state=0x2020000;descs=0x2022000;buffer=0x2023000;params=0x2024000
descriptor=lambda kind,address,pages:struct.pack('<IIQQQQ',kind,0,address,0,pages,8)
u.mem_write(descs,descriptor(0,0,256)+descriptor(7,0x6000000,256))
assert call('efi_map_init',[state,descs,2])==0
sizeptr,keyptr,strideptr,versionptr,addressptr=[params+i for i in (0,4,8,12,16)]
put(sizeptr,0)
assert call('efi_get_memory_map',[state,sizeptr,0,keyptr],[strideptr,versionptr])==0x80000005
assert (get(sizeptr),get(strideptr),get(versionptr))==(80,40,1)
u.mem_write(addressptr,b'\0'*8)
assert call('efi_map_allocate_pages',[state,0,2,2],[addressptr])==0
address=struct.unpack('<Q',u.mem_read(addressptr,8))[0]
assert address==0x6000000
put(sizeptr,4096)
assert call('efi_get_memory_map',[state,sizeptr,buffer,keyptr],[strideptr,versionptr])==0
assert get(sizeptr)==120 and get(keyptr)==2
# Helper signature: map pointer R0; uint64 address aligned to R2/R3; pages on stack.
assert call('efi_map_release_pages',[state,0,address,0],[2])==0
assert call('efi_map_exit',[state,2])==0x80000002
assert call('efi_map_exit',[state,3])==0
assert call('efi_get_memory_map',[state,sizeptr,buffer,keyptr],[strideptr,versionptr])==0x80000003
# Execute the software key queue as ARM machine code too.
queue=0x2026000;key=0x2026100;result=0x2026200
assert call('efi_input_reset',[queue])==0
u.mem_write(result,b'Z'*12)
assert call('efi_input_read_ex',[queue,result])==0x80000006
assert bytes(u.mem_read(result,12))==b'Z'*12
payload=struct.pack('<HHIB3x',0,65,0x80000001,0x80)
u.mem_write(key,payload)
assert call('efi_input_push',[queue,key])==0
assert call('efi_input_read_ex',[queue,result])==0
assert bytes(u.mem_read(result,12))==payload
report=dict(input_queue_ARM_execution=True,passed=True,actual_ARM_machine_code=True,abi='ARM AAPCS32',
            smem_capture_parse_and_input_preservation=True,efi_descriptor_ABI_and_size_negotiation=True,
            page_allocation_release_and_map_key=True,stale_exit_key_rejected=True,
            fixture='Synthetic memory only; not physical phone allocation')
(root/'outputs/verification/arm-memory.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
