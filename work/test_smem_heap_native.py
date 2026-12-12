import sys,struct,json,pickle
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from qcom_smem_heap import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/qcsmem8930.sys')
def fixture(quota=0x100000-STATIC_END):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,0x10000);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x10000)
 h=SmemHeap(quota);u.mmio_map(BASE,0x100000,h.read,None,h.write,None)
 def w(a,v):u.mem_write(a,struct.pack('<I',v))
 for off,val in ((0,BASE+0xc0),(4,BASE+0xd0),(8,0x4040d0),(12,BASE),(16,BASE+0x21c4),(20,3)):w(0x405138+off,val)
 w(0x405130,0x18000);w(0x405ae0+0x24,0) # single-thread no external lock interface
 def query(item,version):
  u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x10001)
  for reg,val in ((UC_ARM_REG_R0,item),(UC_ARM_REG_R1,version),(UC_ARM_REG_R2,0xffffffff)):u.reg_write(reg,val)
  u.emu_start(0x4024a9,0x10000,count=3000);assert u.reg_read(UC_ARM_REG_PC)==0x10000
  return u.reg_read(UC_ARM_REG_R0)
 return h,query
h,q=fixture();assert q(0x6b,0x20000)==1;assert h.allocations[0x6b]==(STATIC_END,128);assert h.word(STATIC_END+0x20)==0x20000
assert q(0x6b,0x20000)==1 and len(h.allocations)==1
h.data[STATIC_END+4:STATIC_END+8]=(0x30000).to_bytes(4,'little') # explicit incompatible-peer negative fixture
assert q(0x6b,0x20000)==0
h2,q2=fixture(0);assert q2(0x6b,0x20000)==0 and not h2.allocations
assert pickle.loads(pickle.dumps(h)).allocations==h.allocations
for f in (lambda:h.write(None,0xc0,4,0,None),lambda:h.write(None,0x44,4,1,None),lambda:h.read(None,0x90000,4,None),lambda:h.write(None,0xc4,4,0x100008,None)):
 try:f()
 except RuntimeError:pass
 else:raise AssertionError('Invalid heap operation accepted')
Path('outputs/verification/smem-heap-native-4b-tests.json').write_text(json.dumps(dict(passed=True,native_guest_allocator=True,native_version_negotiation=True,guest_published_local_version=True,allocation_failure_rejected=True,peer_version_mismatch_rejected=True,unallocated_bounds_rejected=True,persistence=True,scope='Offline single-thread donor-native test; no peer success fabricated'),indent=2));print('PASS: real SMEM allocator/version routine, local version publication, mismatch/OOM/bounds and persistence')
