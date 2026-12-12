from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA,debug_translate,debug_read
from unicorn import *
from unicorn.arm_const import *
base=0x03300000
ranges=[(0,0x10000000),(0x40000000,0x10000000)]
tables,meta=build_identity(ranges,base)
assert len(tables)==0x84000 and meta['mapped_pages']==131072
# Independently walk every ARM32 page; unadvertised ranges must fault.
for section in range(4096):
 l1=struct.unpack_from('<I',tables,section*4)[0]
 valid=section<256 or 1024<=section<1280
 assert bool(l1&3)==valid
 if valid:
  assert l1&3==1
  l2=(l1&0xfffffc00)-base
  for page in range(256):
   entry=struct.unpack_from('<I',tables,l2+page*4)[0]
   assert entry&0xfffff000==(section<<20)|(page<<12)
   assert entry&0xfff==NORMAL_WBWA
for ranges_bad,base_bad in [([(1,4096)],base),([(0,4095)],base),([(0xffffffff,4096)],base),([(0,4096)],base+4096)]:
 try:build_identity(ranges_bad,base_bad)
 except ValueError:pass
 else:raise AssertionError('Invalid mapping accepted')
# CPU executes an aliased read: virtual 0x40000000 -> physical 0x200000.
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
fixture,unused=build_identity([(0,0x4000000),(0x40000000,4096)],base)
fixture=bytearray(fixture)
l1=struct.unpack_from('<I',fixture,1024*4)[0]
struct.pack_into('<I',fixture,(l1&0xfffffc00)-base,0x200000|NORMAL_WBWA)
u.mem_map(base,len(fixture));u.mem_write(base,bytes(fixture))
u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('000091e50000a0e1'))
u.mem_map(0x200000,4096);u.mem_write(0x200000,struct.pack('<I',0x12345678))
install_cpu(u,base);u.reg_write(UC_ARM_REG_R1,0x40000000)
u.emu_start(0x10000,0x10004,count=1)
assert u.reg_read(UC_ARM_REG_R0)==0x12345678
assert debug_translate(u,0x40000000)==0x200000
assert debug_read(u,0x40000000,4)==struct.pack('<I',0x12345678)
assert u.cpr_read(15,0,1,0,0,0,False)&1
faults=[]
def interrupt(uc,number,data):faults.append(number);uc.emu_stop()
u.hook_add(UC_HOOK_INTR,interrupt)
u.reg_write(UC_ARM_REG_R1,0x50000000)
u.emu_start(0x10000,0x10004,count=1)
assert faults,'Missing translation did not cause a CPU exception'
# Reconfigure an alias as uncached (strongly ordered); CPU must accept it.
u2=Uc(UC_ARCH_ARM,UC_MODE_ARM);u2.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
uncached=bytearray(fixture)
struct.pack_into('<I',uncached,(l1&0xfffffc00)-base,0x200000|0x432)
u2.mem_map(base,len(uncached));u2.mem_write(base,bytes(uncached))
u2.mem_map(0x10000,4096);u2.mem_write(0x10000,bytes.fromhex('000091e50000a0e1'))
u2.mem_map(0x200000,4096);u2.mem_write(0x200000,struct.pack('<I',0x87654321))
install_cpu(u2,base);u2.reg_write(UC_ARM_REG_R1,0x40000000)
u2.emu_start(0x10000,0x10004,count=1)
assert u2.reg_read(UC_ARM_REG_R0)==0x87654321
report=dict(uncached_page_CPU_access=True,passed=True,page_size=4096,mapped_ram_bytes=512*1024*1024,table_storage_bytes=len(tables),all_identity_entries_and_unmapped_gaps_checked=True,actual_cpu_nonidentity_translation=True,missing_translation_raises_cpu_exception=True,scope='Synthetic emulation, not Nokia hardware')
Path('outputs/verification/arm-mmu.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
