import sys,json,struct,copy
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
import pefile
from armv7_mmu import build_identity,install_cpu
from qcom_bam_control import BamControl,BASE,apply_fifo_upgrade
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/QCHalExtQ8x60Bam.dll');cases=[]
for mmu in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_write(0x11000,p.get_data(0x1000,4096))
 m=BamControl();u.mmio_map(BASE,8192,m.read,None,m.write,None);address=0xffd04000 if mmu else BASE
 if mmu:
  tables,_=build_identity([(0x10000,0x50000),(address,8192)],0x40000);u.mem_write(0x40000,tables)
  l1=struct.unpack('<I',u.mem_read(0x40000+(address>>20)*4,4))[0]
  for page in [0,1]:u.mem_write((l1&~1023)+(((address+page*4096)>>12)&255)*4,struct.pack('<I',BASE+page*4096|0x97))
  install_cpu(u,0x40000)
 for index in range(16):
  offset=0x1000+index*0x40;physical=0x4db33000+index*0x10000
  m.write(u,offset+0x24,4,physical+0x1000,None);m.write(u,offset+0x20,4,0x08000000,None)
  for size in [8,0x1000,0xfff8]:
   u.reg_write(UC_ARM_REG_R5,address);u.reg_write(UC_ARM_REG_R1,index);u.reg_write(UC_ARM_REG_R2,physical);u.reg_write(UC_ARM_REG_R0,size)
   u.emu_start(0x11913,0x11936,count=30)
   assert u.reg_read(UC_ARM_REG_PC)==0x11936 and not m.record['errors']
   f=m.fifos[index];assert f['desc_addr']==physical and f['desc_bytes']==size and f['data_bytes']==0x800
   assert m.read(u,offset+0x20,4,None)==0x08000000|size and m.read(u,offset,4,None)==0
   cases.append(dict(mmu=mmu,pipe=index,descriptor_bytes=size,original_donor_fifo_setup=True,upper_data_size_preserved=True))
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);m=BamControl();guards=[]
for offset,value in [(0x101c,0x1003),(0x1020,3),(0x102c,3),(0x1028,0x10000),(0x1000,8),(0x1018,8)]:
 before=copy.deepcopy(m.fifos)
 try:m.write(u,offset,4,value,None)
 except RuntimeError:pass
 else:raise AssertionError((offset,value))
 assert m.fifos==before;guards.append([offset,value])
m.write(u,0x101c,4,0xfffffff8,None)
try:m.write(u,0x1020,4,16,None)
except RuntimeError:pass
else:raise AssertionError('FIFO overflow accepted')
assert m.fifos[0]['desc_bytes']==0
m.write(u,0x4,4,1,None);assert all(value==0 for value in m.fifos[0].values())
# The two-page state-preserving upgrade and native access to its added page.
v=Uc(UC_ARCH_ARM,UC_MODE_THUMB);v.mem_map(0x10000,4096);old=BamControl();old.state['ctrl']=2;old.pipes[0]['ctrl']=0x22;v.mmio_map(BASE,4096,old.read,None,old.write,None)
g=dict(u=v,bam_control_model=old,kernel_instruction_estimate=42,kernel_debug_events=[],out=dict(faults=[dict(address='0x1240301c',pc='0x803ae91e')]))
before=(v.reg_read(UC_ARM_REG_PC),v.reg_read(UC_ARM_REG_CPSR));plan=dict(plan_id='fixture',checkpoint_instructions=42)
apply_fifo_upgrade(g,plan);new=g['bam_control_model'];assert before==(v.reg_read(UC_ARM_REG_PC),v.reg_read(UC_ARM_REG_CPSR))
assert new.state is old.state and new.pipes is old.pipes and new.profile is old.profile;assert apply_fifo_upgrade(g,plan) is None
v.mem_write(0x10000,bytes.fromhex('0a6001357047'));v.reg_write(UC_ARM_REG_R1,BASE+0x101c);v.reg_write(UC_ARM_REG_R2,0x4db33000);v.reg_write(UC_ARM_REG_LR,0x10101)
v.emu_start(0x10001,0x10100,count=10);assert new.fifos[0]['desc_addr']==0x4db33000
# A native descriptor-submission request stops at its instruction, without
# changing consumer/FIFO state or executing the following ADD.
v.reg_write(UC_ARM_REG_R1,BASE+0x1018);v.reg_write(UC_ARM_REG_R2,8);v.reg_write(UC_ARM_REG_R5,0x1234);before=copy.deepcopy(new.fifos)
try:v.emu_start(0x10001,0x10100,count=10)
except RuntimeError as e:assert 'transfer engine' in str(e)
else:raise AssertionError('Submission falsely completed')
assert v.reg_read(UC_ARM_REG_PC)==0x10000 and v.reg_read(UC_ARM_REG_R5)==0x1234 and before==new.fifos
Path('outputs/verification/bam-fifo-controls.json').write_text(json.dumps(dict(passed=True,native_donor_cases=cases,guards=guards,overflow_rejected=True,reset_clears_config=True,state_preserving_two_page_upgrade=True,native_submission_stops_without_result=True,scope='FIFO configuration only; descriptor submission is intentionally unsupported'),indent=2));print('96 original donor FIFO setup cases passed; overflow, reset, state preservation and native submission guard verified')
