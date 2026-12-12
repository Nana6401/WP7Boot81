import sys,pickle,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_slimbus_config import SlimbusConfig,BASE
from slimbus_disabled_pgd import DisabledPgd
results=[]
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=SlimbusConfig();m.pgd=DisabledPgd();u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mmio_map(BASE+4096,4096,m.read_high,None,m.write_high,None);va=0x91b21000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,8192)],0x40000);u.mem_write(0x40000,tables)
  for off in (0,4096):
   v=va+off;l1=struct.unpack('<I',u.mem_read(0x40000+(v>>20)*4,4))[0];u.mem_write((l1&~1023)+((v>>12)&255)*4,struct.pack('<I',(BASE+off)|0x97))
  install_cpu(u,0x40000)
 # Actual donor LDR r3,[r0,r7] capability read, followed by unsigned-byte extraction.
 u.mem_write(0x10000,bytes.fromhex('c359dbb27047'));u.reg_write(UC_ARM_REG_R0,va);u.reg_write(UC_ARM_REG_R7,0x1004);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=3);assert u.reg_read(UC_ARM_REG_R3)==24
 for port in range(24):
  for reg in (0,4,8,12,16,20,24):assert m.access(0x1080+port*32+reg,4)==0
 for bank in range(6):
  for reg in (0,4,8,12,16):assert m.access(0x1600+bank*32+reg,4)==0
 for off,size,value in ((0x1004,4,24),(0x1080,4,1),(0x108c,4,1),(0x1600,4,1),(0x1080,1,0),(0x1380,4,0),(0x16c0,4,0)):
  try:m.access(off,size,True,value)
  except RuntimeError:pass
  else:raise AssertionError((off,size,value))
 assert pickle.loads(pickle.dumps(m)).pgd.port_count==24
 results.append(dict(translated=translated,ports=24,disabled_counters=6,activation_rejected=True))
Path('outputs/verification/slimbus-disabled-pgd-3750m-tests.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('PASS: native direct/translated port-count read, disabled port/counter resets, persistence and activation/range/width guards')
