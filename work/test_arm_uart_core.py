from pathlib import Path
import sys,struct,json
root=Path.cwd();sys.path.insert(0,'work/analysis-deps')
from elftools.elf.elffile import ELFFile
from unicorn import *
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
with (root/'work/uartdm_tx.elf').open('rb') as file:
 e=ELFFile(file);segments=[s for s in e.iter_segments() if s['p_type']=='PT_LOAD' and s['p_memsz']]
 low=min(s['p_vaddr'] for s in segments)&~4095;high=(max(s['p_vaddr']+s['p_memsz'] for s in segments)+4095)&~4095
 u.mem_map(low,high-low)
 for s in segments:u.mem_write(s['p_vaddr'],s.data())
 symbols={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols()}
u.mem_map(0x10000,4096);u.mem_map(0x2000000,0x10000);u.mem_map(0x3000000,0x20000)
ops=0x2000000;data=ops+0x100;accepted=ops+0x200;sp=0x300f000;read=0x3010000;write=read+4;barrier=read+8
events=[]
def callback(uc,address,size,unused):
 assert u.reg_read(UC_ARM_REG_R0)==0x1234
 if address==read:events.append(('read',u.reg_read(UC_ARM_REG_R1)));u.reg_write(UC_ARM_REG_R0,12)
 elif address==write:events.append(('write',u.reg_read(UC_ARM_REG_R1),u.reg_read(UC_ARM_REG_R2)))
 else:events.append(('barrier',))
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,callback,begin=read,end=barrier)
u.mem_write(ops,struct.pack('<4I',0x1234,read,write,barrier));u.mem_write(data,b'ABCDE');u.mem_write(accepted,b'\xff'*4);u.mem_write(sp,struct.pack('<I',accepted))
for reg,value in [(UC_ARM_REG_R0,ops),(UC_ARM_REG_R1,data),(UC_ARM_REG_R2,5),(UC_ARM_REG_R3,4),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
u.emu_start(symbols['uartdm_tx'],0x10000,count=100000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==0
assert struct.unpack('<I',u.mem_read(accepted,4))[0]==5
assert [e for e in events if e[0]=='write']==[('write',0x40,5),('write',0x10,0x300),('write',0x70,0x44434241),('write',0x70,0x45)]
# Test the compiled C MMIO binding and ARM barriers, using a synthetic bank.
port=ops+0x300;bank=ops+0x400
for reg,value in [(UC_ARM_REG_R0,port),(UC_ARM_REG_R1,bank),(UC_ARM_REG_R2,256),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
u.emu_start(symbols['uartdm_bind_mapped'],0x10000,count=10000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==0
u.mem_write(bank+8,struct.pack('<I',12));u.mem_write(accepted,bytes(4))
for reg,value in [(UC_ARM_REG_R0,port+8),(UC_ARM_REG_R1,data),(UC_ARM_REG_R2,5),(UC_ARM_REG_R3,4),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
u.emu_start(symbols['uartdm_tx'],0x10000,count=100000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==0
assert struct.unpack('<I',u.mem_read(accepted,4))[0]==5
assert struct.unpack('<I',u.mem_read(bank+0x40,4))[0]==5
assert struct.unpack('<I',u.mem_read(bank+0x70,4))[0]==0x45
report=dict(native_C_MMIO_callbacks_and_ARM_barriers=True,passed=True,actual_ARM_machine_code=True,AAPCS32_callbacks_and_fifth_argument=True,ordered_register_sequence_and_packing=True,scope='Synthetic MMIO callbacks on Cortex-A8 emulator; no on-device UART test')
(root/'outputs/driver-port/uart/arm-tests.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
