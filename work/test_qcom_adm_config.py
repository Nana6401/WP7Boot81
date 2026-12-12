import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');sys.path.insert(0,'work')
from unicorn import *
from unicorn.arm_const import *
from qcom_adm_config import AdmConfig,BASE
from armv7_mmu import build_identity,install_cpu
import struct
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096)
# Exact observed indexed store followed by a native read from the same target.
u.mem_write(0x10000,bytes.fromhex('cf50cc5804310138fad17047'))
u.reg_write(UC_ARM_REG_LR,0x10101)
u.reg_write(UC_ARM_REG_R0,16);u.reg_write(UC_ARM_REG_R1,0xb00);u.reg_write(UC_ARM_REG_R3,BASE);u.reg_write(UC_ARM_REG_R7,3)
m=AdmConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
u.emu_start(0x10001,0x10100,count=200)
assert m.config==[3]*16 and u.reg_read(UC_ARM_REG_R4)==3 and u.reg_read(UC_ARM_REG_R0)==0
assert len(m.record['accesses'])==32 and not m.record['errors']
guards=[]
for offset,size,value in [(0,4,0),(0xb40,4,0),(0xb00,2,0),(0xb01,4,0),(0xb00,4,8)]:
 before=list(m.config)
 try:m.write(u,offset,size,value,None)
 except RuntimeError:pass
 else:raise AssertionError((offset,size,value))
 assert m.config==before;guards.append([offset,size,value])
# A real unsupported native MMIO write must stop before the following ADD.
u.mem_write(0x10000,bytes.fromhex('cf5001357047'));u.ctl_remove_cache(0x10000,0x10010);u.reg_write(UC_ARM_REG_R1,0);u.reg_write(UC_ARM_REG_R5,0x1234)
try:u.emu_start(0x10001,0x10100,count=10)
except RuntimeError:pass
else:raise AssertionError('Unknown register was accepted')
assert u.reg_read(UC_ARM_REG_R5)==0x1234
assert u.reg_read(UC_ARM_REG_PC)==0x10000
# Repeat through the observed high-VA, device-memory translation. The aperture
# remains MMIO and is not allocated as RAM by the fixture or the model.
v=Uc(UC_ARCH_ARM,UC_MODE_THUMB);v.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);v.mem_map(0x10000,0x50000)
tables,_=build_identity([(0x10000,0x50000),(0xffc3c000,4096)],0x40000);v.mem_write(0x40000,tables)
l1=struct.unpack('<I',v.mem_read(0x40000+(0xffc3c000>>20)*4,4))[0];pte=(l1&~1023)+((0xffc3c000>>12)&255)*4
v.mem_write(pte,struct.pack('<I',BASE|0x97));mm=AdmConfig();v.mmio_map(BASE,4096,mm.read,None,mm.write,None)
v.mem_write(0x10000,bytes.fromhex('cf50cc5804310138fad17047'));install_cpu(v,0x40000)
v.reg_write(UC_ARM_REG_R0,16);v.reg_write(UC_ARM_REG_R1,0x20b00);v.reg_write(UC_ARM_REG_R3,0xffc1c000);v.reg_write(UC_ARM_REG_R7,3);v.reg_write(UC_ARM_REG_LR,0x10101)
v.emu_start(0x10001,0x10100,count=200);assert mm.config==[3]*16 and v.reg_read(UC_ARM_REG_R4)==3 and not mm.record['errors']
Path('outputs/verification/adm-config-controls.json').write_text(json.dumps(dict(passed=True,native_channel_config_and_readback_count=32,high_va_device_memory_translation=True,no_following_instruction_after_unknown_access=True,pc_retained_at_unsupported_write=True,rejected_writes=guards,scope='Configuration register control only; DMA commands/results unsupported'),indent=2));print('32 native direct/MMU channel configuration cases passed; unsupported access retains fault PC')
