import runpy,sys
sys.path[:0]=['work','work/analysis-deps']
d=runpy.run_path('work/test_tsens_bus.py')
from donor_gcc_config import GccConfig
from unicorn.arm_const import *
u=d['u'];bus=d['bus'];pattern=d['pattern'];base=d['BASE'];virtual=d['virtual'];alias=d['alias'];load=d['load']
bus.aliases=[virtual,alias];bus.model=GccConfig(d['model'])
assert load(alias+0x2190)==0
u.reg_write(UC_ARM_REG_R0,alias+0x2190);u.reg_write(UC_ARM_REG_R1,15);u.reg_write(UC_ARM_REG_LR,0x15001)
u.emu_start(d['write_pc']|1,0x15000,count=10)
assert load(alias+0x2190)==15 and load(virtual+0x2190)==15
assert bytes(u.mem_read(base,0x4000))==pattern
for call in [lambda:bus.model.write(0x2190,16),lambda:load(alias+0x2194)]:
 try:call()
 except RuntimeError:pass
 else:raise AssertionError('Unmodeled GCC accepted')
assert bytes(u.mem_read(base,0x4000))==pattern
print('PASS: approved aliases share finite GCC configuration latches; native accessor execution and unchanged colliding RAM; unsupported bits/registers rejected')
# Original donor read/OR/store sequence, its actual read/write wrappers and the
# verified translated alias; stop before the next native caller instruction.
u.mem_map(0x400000,(d['donor'].OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
u.mem_write(0x400000,d['donor'].get_memory_mapped_image())
# Extend the test MMU with the preferred donor image. Existing alias entries stay.
from armv7_mmu import build_identity,install_cpu
import struct
ranges=[(0x10000,0x50000),(0x400000,(d['donor'].OPTIONAL_HEADER.SizeOfImage+4095)&~4095),(virtual,0x4000),(alias,0x4000)]
tables,_=build_identity(ranges,0x40000);u.mem_write(0x40000,tables)
for start in [virtual,alias]:
 for off in range(0,0x4000,4096):
  first=int.from_bytes(u.mem_read(0x40000+((start+off)>>20)*4,4),'little');entry=(first&~1023)+(((start+off)>>12)&255)*4;u.mem_write(entry,struct.pack('<I',base+off|0x97))
install_cpu(u,0x40000)
from donor_gcc_bus import GccBus
other=GccBus(u,bus.model,virtual,0x4131d0,0x4131e0);other.aliases=[virtual,alias]
u.reg_write(UC_ARM_REG_R5,alias+0x2820);u.reg_write(UC_ARM_REG_R4,0x40);u.reg_write(UC_ARM_REG_SP,0x30000)
u.emu_start(0x41e25d,0x41e26c,count=100)
assert bus.model.values[0x2820]==0x40 and u.reg_read(UC_ARM_REG_PC)==0x41e26c
assert bytes(u.mem_read(base,0x4000))==pattern
try:bus.model.write(0x2820,0x80)
except RuntimeError:pass
else:raise AssertionError('Unsupported fields accepted')
print('PASS: original SDC1 HWCG read/OR/store completed; unsupported bits rejected; physical RAM unchanged')
