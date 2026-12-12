import sys,struct,copy
sys.path.insert(0,'work/analysis-deps')
import pefile
from unicorn import *
from unicorn.arm_const import *
from qcom_rpm_model import RpmModel,BASE,IPC_BASE
from qcom_mpm_config import MpmConfig,REQ,ACK
from gicv2_model import GicV2
from armv7_mmu import build_identity,install_cpu
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
for mmu in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
 ranges=[(0x10000,0x50000),(0x4ac000,4096),(0x4cc000,4096),(0x4ce000,4096)]
 for a,n in ranges:u.mem_map(a,n)
 u.mem_write(0x10000,p.get_data(0x13000,0x500));m=RpmModel(GicV2(1));u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mmio_map(IPC_BASE,4096,m.ipc_read,None,m.ipc_write,None)
 rpm_va=0xffd04000 if mmu else BASE;ipc_va=0xffe01000 if mmu else IPC_BASE
 if mmu:
  tables,_=build_identity(ranges+[(rpm_va,4096),(ipc_va,4096)],0x40000);u.mem_write(0x40000,tables)
  for va,pa in ((rpm_va,BASE),(ipc_va,IPC_BASE)):
   first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];entry=(first&~1023)+((va>>12)&255)*4;u.mem_write(entry,struct.pack('<I',pa|0x97))
  install_cpu(u,0x40000)
 for i in range(64):u.mem_write(0x4ac690+i*8,struct.pack('<II',i%4,0))
 u.mem_write(0x4ce0fc,struct.pack('<I',ipc_va));u.reg_write(UC_ARM_REG_R1,rpm_va);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x15001)
 u.emu_start(0x10269,0x15000,count=10000)
 assert u.reg_read(UC_ARM_REG_PC)==0x15000 and u.reg_read(UC_ARM_REG_SP)==0x30000
 assert m.mpm.request==[0,0,0xcccccccc,0xcccccccc,0xaaaaaaaa,0xaaaaaaaa,0xffffffff,0xffffffff]
 assert m.mpm.record['notifications']==66 and m.mpm.pending==[0,0]
 assert not m.record['transactions'] and not any(m.ctrl[3:]) and not any(m.gic.pending)
 assert m.mpm.record['committed']==m.mpm.request
m=MpmConfig();m.pending[:]=[0xff,0xf0];m.write(REQ+24,4,0x0f);m.notify();assert m.pending==[0xf0,0xf0]
assert m.read(ACK,4)==0xf0
for off,size,value in ((ACK,4,0),(REQ,2,0),(REQ+1,4,0),(REQ+32,4,0)):
 try:m.write(off,size,value);raise AssertionError('Invalid vMPM write accepted')
 except RuntimeError:pass
m.write(REQ,4,1);before=copy.deepcopy(m.record)
try:m.notify();raise AssertionError('Armed wake accepted')
except RuntimeError as e:assert 'wake-event backend' in str(e)
assert before==m.record
print('Original 64-pin donor initialization and 66 configuration notifications passed in direct/MMU modes; clear/pending, widths, readonly status and armed-wake rejection passed')
