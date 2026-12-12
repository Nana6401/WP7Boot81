"""Finite profile, original donor query routine and rejected activation/status."""
import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_tsens import Tsens
from donor_gcc_config import GccConfig,MASKS
from gcc_clock_queries import REGISTERS
assert len(REGISTERS)==84 and REGISTERS[0x2e80]=='PRNG_CLK_NS' and not set(REGISTERS)&set(MASKS)
donor=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
assert donor.get_data(0x1c26c,4)==bytes.fromhex('2de9f048')
for translated in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);image=0x10000000
 u.mem_map(image,0xdc000);u.mem_write(image,donor.get_memory_mapped_image());m=GccConfig(Tsens(lambda:0,0,0xff00ff00,[114]*10,status_control=15))
 u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o) if s==4 and not o&3 else (_ for _ in ()).throw(RuntimeError('width')),None,lambda *args:None,None)
 virtual=0xffd00000 if translated else 0x900000
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(image,0xdc000),(virtual,0x4000)],0x40000);u.mem_write(0x40000,tables)
  for off in range(0,0x4000,4096):
   va=virtual+off;first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',0x900000+off|0x97))
  install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('10687047'))
 for off in REGISTERS:
  u.reg_write(UC_ARM_REG_R2,virtual+off);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2);assert u.reg_read(UC_ARM_REG_R0)==0
 for ns in [0x2928,0x286c,0x2b34,0x372c]:
  assert ns in REGISTERS and ns-4 in REGISTERS
  for address,value in [(0x21008,0x21100),(0x21100,0x21200),(0x21208,0x21300),(0x21300,virtual+ns)]:u.mem_write(address,struct.pack('<I',value))
  u.mem_write(0x22000,b'\xcc'*24);u.reg_write(UC_ARM_REG_R0,0x21000);u.reg_write(UC_ARM_REG_R1,0x22000);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x25001)
  n=len(m.record['accesses']);u.emu_start(image+0x1c26c|1,0x25000,count=160)
  assert u.reg_read(UC_ARM_REG_PC)==0x25000 and u.reg_read(UC_ARM_REG_SP)==0x30000
  assert [e['offset'] for e in m.record['accesses'][n:]]==[hex(ns),hex(ns-4)]
  fields=struct.unpack('<6I',u.mem_read(0x22000,24));assert fields[1:5]==(1,0,0,0),fields
 from gcc_sdc_apps import NS,MD
 for off in set(REGISTERS)-set(NS)-set(MD):
  for value in [0,0x10,0x200,0xffffffff]:
   before=dict(m.values)
   try:m.write(off,value);raise AssertionError('Accepted activation/configuration write')
   except RuntimeError:pass
   assert m.values==before
 for off in [0x2fcc,0x30d8,0x2b40,0x2914]:
  try:m.read(off);raise AssertionError('Accepted unknown/status register')
  except RuntimeError:pass
print('PASS: 84 documented NS/MD reads; eight original donor query routines via direct/translated MMIO; unsupported configuration/status/unknown accesses rejected; SDC clocks covered separately')
