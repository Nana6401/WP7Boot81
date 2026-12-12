import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from qcom_mmcc_config import MmccConfig,BASE,MASKS
from armv7_mmu import build_identity,install_cpu
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/DRIVERS/QCpep8930.sys')
for mmu in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
 size=(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095
 ranges=[(0x400000,size),(0x10000,0x50000)]
 for a,n in ranges:u.mem_map(a,n)
 u.mem_write(0x400000,p.get_memory_mapped_image());m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
 va=0x86c00000 if mmu else BASE
 if mmu:
  tables,_=build_identity(ranges+[(va,4096)],0x40000);u.mem_write(0x40000,tables)
  first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];entry=(first&~1023)+((va>>12)&255)*4;u.mem_write(entry,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x4ced34,struct.pack('<I',va));u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001)
 u.mem_write(0x10000,bytes.fromhex('00bf00bf'))
 u.hook_add(UC_HOOK_CODE,lambda uc,a,s,d:uc.emu_stop(),begin=0x10000,end=0x10000)
 u.emu_start(0x41ce31,0x10004,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_SP)==0x30000 and not m.record['errors']
 assert len([e for e in m.record['accesses'] if e['write']])==62
 assert set(m.registers)==set(MASKS)
 assert m.registers[0x80]==0xff0000 and m.registers[0xf8]==0xc0ff0000
 # Unlisted registers, status, output bits outside finite scenario fail closed.
 for off,val in [(0x334,0),(0x1c8,0),(0x80,1),(0x18,1<<24),(0x4c,1)]:
  try:m.access(off,4,True,val)
  except RuntimeError:pass
  else:raise AssertionError('Unmodeled operation accepted')
print('PASS: original complete donor MMCC initializer in direct and translated modes; unknown/status/unsupported-bit controls rejected. This validates the finite virtual scenario, not hardware accuracy.')
