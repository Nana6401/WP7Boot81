import sys,struct,copy,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
import pefile
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_irq_entry import enter_irq
from gicv2_model import GicV2
from qcom_rpm_model import RpmModel,BASE,IPC_BASE,ACK_IRQ,RESOURCES

def cpu():
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);return u
def rd(m,u,off):return m.read(u,off,4,None)
def wr(m,u,off,val):m.write(u,off,4,val,None)
def submit(m,u):m.ipc_write(u,8,4,4,None)
def protocol_state(m):return copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.sequence,m.gic.pending,m.gic.levels,m.record['transactions']))
def fails(call,contains):
 try:call();raise AssertionError('Expected rejection: '+contains)
 except RuntimeError as error:assert contains in str(error),(contains,str(error))
def stage(m,u,sel,value,context=1):
 wr(m,u,0x400,3);target=RESOURCES[sel][0];wr(m,u,0x600+4*target,value)
 for i in range(4):wr(m,u,0x42c+4*i,(1<<(sel%32)) if i==sel//32 else 0)
 wr(m,u,0x40c,context)

donor=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
native=[]
for mmu in (False,True):
 u=cpu();m=RpmModel(GicV2(1));u.mmio_map(BASE,4096,m.read,None,m.write,None)
 address=0xffd04000 if mmu else BASE
 if mmu:
  tables,_=build_identity([(0x10000,0x50000),(address,4096)],0x40000);u.mem_write(0x40000,tables)
  l1=struct.unpack('<I',u.mem_read(0x40000+(address>>20)*4,4))[0];entry=(l1&~1023)+((address>>12)&255)*4
  u.mem_write(entry,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x11000,donor.get_data(0x2ce40,0x18));u.reg_write(UC_ARM_REG_R2,address)
 for reg,value in [(UC_ARM_REG_R5,3),(UC_ARM_REG_R4,0),(UC_ARM_REG_R8,1)]:u.reg_write(reg,value)
 u.emu_start(0x11001,0x11018,count=30);assert u.reg_read(UC_ARM_REG_PC)==0x11018 and m.ctrl[:3]==[3,0,1]
 u.mem_write(0x12000,donor.get_data(0x2ce6a,6));u.reg_write(UC_ARM_REG_R3,address);u.emu_start(0x12001,0x12006,count=10)
 assert [u.reg_read(r) for r in (UC_ARM_REG_R4,UC_ARM_REG_R2,UC_ARM_REG_R3)]==[3,0,0]
 assert not m.record['transactions'] and not m.gic.pending[1]
 stage(m,u,3,4);submit(m,u)
 # Original donor queue gate requires consumed context and selection words zero.
 u.mem_write(0x13000,donor.get_data(0x2db84,0x18));u.reg_write(UC_ARM_REG_R1,address)
 u.emu_start(0x13001,0x13018,count=40)
 assert u.reg_read(UC_ARM_REG_PC)==0x13018 and u.reg_read(UC_ARM_REG_R3)==0
 native.append(dict(mmu=mmu,original_donor_version_write_readback_and_firmware_read=True))

# The original donor comparison branches to its fatal path on version mismatch.
for major in (0,2,3):
 u=cpu();u.mem_map(0x448000,4096);u.mem_write(0x448114,struct.pack('<I',0x12081))
 u.mem_write(0x12000,donor.get_data(0x2ce8a,0x14));u.reg_write(UC_ARM_REG_R4,major)
 u.emu_start(0x12001,0x12014 if major==3 else 0x12080,count=40)
 assert u.reg_read(UC_ARM_REG_PC)==(0x12014 if major==3 else 0x12080)
 if major!=3:assert u.reg_read(UC_ARM_REG_R0)==0x1300

cases=0
for sel in RESOURCES:
 for context in (1,2):
  u=cpu();m=RpmModel(GicV2(1));value=4 if sel==3 else 1 if RESOURCES[sel][3] else 123456
  stage(m,u,sel,value,context);assert rd(m,u,0x43c)==0 and not m.record['transactions']
  submit(m,u);target,status,name,_=RESOURCES[sel]
  assert m.ctrl[3:15]==[0]*12
  assert rd(m,u,0x43c)==context and rd(m,u,0x45c+4*(sel//32))==1<<(sel%32)
  assert rd(m,u,0xa00+4*target)==value and m.backend.votes[str(context)][name]==value
  assert rd(m,u,4*status)==(value if context==1 else 0) and rd(m,u,0x1c)==2
  assert m.gic.levels[ACK_IRQ]
  before=protocol_state(m);fails(lambda:submit(m,u),'cleared');assert before==protocol_state(m)
  for i in range(8):wr(m,u,0x45c+4*i,0)
  wr(m,u,0x43c,0);assert not m.gic.levels[ACK_IRQ]
  fails(lambda:submit(m,u),'one active/sleep')
  cases+=1

u=cpu();m=RpmModel(GicV2(1));stage(m,u,5,1)
before=protocol_state(m);wr(m,u,0x42c,(1<<5)|(1<<30));before=protocol_state(m)
fails(lambda:submit(m,u),'selector 30');assert protocol_state(m)==before
wr(m,u,0x42c,1<<5);wr(m,u,0x600+25*4,2);before=protocol_state(m)
fails(lambda:submit(m,u),'exceeds');assert protocol_state(m)==before
wr(m,u,0x600+25*4,1);wr(m,u,0x400,2);before=protocol_state(m)
fails(lambda:submit(m,u),'mismatch');assert protocol_state(m)==before
wr(m,u,0x400,3);wr(m,u,0x42c,0);fails(lambda:submit(m,u),'empty')
for off in (0,0xa00,0x4fc,0xffc):fails(lambda off=off:wr(m,u,off,3),'not software-writable')
fails(lambda:wr(m,u,0x43c,1),'zero clear');fails(lambda:wr(m,u,0x410,1),'higher')
fails(lambda:wr(m,u,0x40c,3),'context');fails(lambda:m.read(u,0,2,None),'width')
fails(lambda:m.read(u,1,4,None),'alignment');fails(lambda:rd(m,u,0x200),'status')
fails(lambda:m.ipc_write(u,8,4,1,None),'doorbell');fails(lambda:m.ipc_read(u,8,4,None),'readable')
m=RpmModel(GicV2(1));wr(m,u,0x400,3);wr(m,u,0x42c,1<<5);wr(m,u,0x40c,1)
fails(lambda:submit(m,u),'initialized')
for context in (1,2):
 for value in (0,2,4,6,16,18,20,22):
  u=cpu();m=RpmModel(GicV2(1));stage(m,u,3,value,context);submit(m,u)
  assert m.backend.votes[str(context)]['rpm_control']==value and m.ack[18]==value;cases+=1
u=cpu();m=RpmModel(GicV2(1));stage(m,u,3,21);before=protocol_state(m)
fails(lambda:submit(m,u),'control bits');assert protocol_state(m)==before

# Native IPC store -> GIC IRQ51 -> native clear/EOI -> exception return.
u=cpu();gic=GicV2(1);m=RpmModel(gic);u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mmio_map(IPC_BASE,4096,m.ipc_read,None,m.ipc_write,None)
u.mmio_map(GicV2.CPU,4096,lambda u,o,s,d:gic.access(GicV2.CPU+o,s),None,lambda u,o,s,v,d:gic.access(GicV2.CPU+o,s,True,v),None)
gic.access(gic.DIST,4,True,1);gic.access(gic.CPU,4,True,1);gic.access(gic.DIST+0x104,4,True,1<<(ACK_IRQ-32));gic.access(gic.DIST+0x800+ACK_IRQ,1,True,1)
stage(m,u,5,1)
u.mem_write(0x11000,bytes.fromhex('016007247047'));u.reg_write(UC_ARM_REG_R0,IPC_BASE+8);u.reg_write(UC_ARM_REG_R1,4);u.emu_start(0x11001,0x11002,count=1)
assert gic.next_irq()==ACK_IRQ and len(m.record['transactions'])==1
with open('work/rpm_irq_fixture.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl|1<<30)&~(1<<13))
u.reg_write(UC_ARM_REG_CPSR,0x12);u.reg_write(UC_ARM_REG_SP,0x41000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_PC,0x11003)
event=enter_irq(u);u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x11004,count=100)
assert u.reg_read(UC_ARM_REG_PC)==0x11004 and u.reg_read(UC_ARM_REG_R4)==7
assert struct.unpack('<I',u.mem_read(0x30000,4))[0]==ACK_IRQ
assert gic.acknowledgements==[ACK_IRQ] and gic.eois==[ACK_IRQ] and gic.next_irq()==1023 and not gic.active[1]
assert not m.ctrl[15] and not gic.levels[ACK_IRQ]
proof=dict(passed=True,native_version_cases=native,virtual_resource_context_cases=cases,native_donor_mismatch_cases=3,native_doorbell_irq_ack_clear_eoi_return=True,transactional_rejection_and_access_guards=True,scope='Bounded virtual RPM protocol and logical clock/control votes; no donor coprocessor execution or phone power validation')
Path('outputs/verification/rpm-protocol-tests-20261119.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
