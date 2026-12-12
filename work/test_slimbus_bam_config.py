import sys,struct,pickle,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from slimbus_bam_config import *
pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/DRIVERS/qckmbam8930.sys');code=pe.get_data(0x14b8,0x90);results=[]
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=SlimbusBam();u.mmio_map(BASE,8192,m.read,None,m.write,None);va=0x86ff6000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,8192)],0x40000);u.mem_write(0x40000,tables)
  for off in (0,4096):
   v=va+off;l1=struct.unpack('<I',u.mem_read(0x40000+(v>>20)*4,4))[0];u.mem_write((l1&~1023)+((v>>12)&255)*4,struct.pack('<I',(BASE+off)|0x97))
  install_cpu(u,0x40000)
 u.mem_write(0x10000,code);u.reg_write(UC_ARM_REG_R0,va);u.reg_write(UC_ARM_REG_R1,1);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=100)
 assert u.reg_read(UC_ARM_REG_PC)==0x10800 and m.state['ctrl']==2 and m.state['threshold']==0x2000 and m.ee_masks==[0,0x80000000,0,0] and m.state['irq_enable']==6
 assert m.read(u,0x1880,4,None)==0
 clone=pickle.loads(pickle.dumps(m));assert clone.ee_masks==m.ee_masks
 for off,value in ((0x1800,0),(0x1884,0x10000),(0x1a04,0),(0x1018,8)):
  try:m.write(u,off,4,value,None)
  except RuntimeError:pass
  else:raise AssertionError((off,value))
 m.write(u,0xf80,4,1,None);assert m.ee_masks==[0]*4 and not any(p['ctrl'] for p in m.pipes)
 results.append(dict(translated=translated,donor_init_native=True,no_completion=True))
Path('outputs/verification/slimbus-bam-3750m-tests.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('PASS: native donor SLIMbus BAM init, direct/translated MMIO, independent EE masks, reset, persistence, invalid mask/EE and DMA-doorbell rejection')

# Execute the donor's EE/VMID policy programming helper, including global owner.
u.mem_write(0x10000,pe.get_data(0x1550,0x12c));u.reg_write(UC_ARM_REG_R0,va);u.reg_write(UC_ARM_REG_R1,3);u.reg_write(UC_ARM_REG_R2,31);u.reg_write(UC_ARM_REG_R3,0x80000005);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_LR,0x10801)
m.write(u,0xf80,4,0,None);u.ctl_remove_cache(0x10000,0x10200);u.emu_start(0x10001,0x10800,count=1000)
assert m.trust[0]==m.trust[2]==m.trust_global==0x1f03 and m.trust[1]==0
print('PASS: native four-EE capability and donor EE/VMID policy setup, with bounded trust latches')