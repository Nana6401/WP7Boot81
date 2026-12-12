import sys,json,struct,copy
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
import pefile
from armv7_mmu import build_identity,install_cpu
from qcom_bam_control import BamControl,BASE,apply_upgrade
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/QCHalExtQ8x60Bam.dll')
cases=[]
for mmu in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000)
 u.mem_write(0x11000,p.get_data(0x1000,4096));m=BamControl();u.mmio_map(BASE,4096,m.read,None,m.write,None)
 address=0xffd04000 if mmu else BASE
 if mmu:
  tables,_=build_identity([(0x10000,0x50000),(address,4096)],0x40000);u.mem_write(0x40000,tables)
  l1=struct.unpack('<I',u.mem_read(0x40000+(address>>20)*4,4))[0];entry=(l1&~1023)+((address>>12)&255)*4
  u.mem_write(entry,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.reg_write(UC_ARM_REG_R4,0x18000);u.reg_write(UC_ARM_REG_SP,0x20000)
 u.mem_write(0x18068,struct.pack('<I',address));u.mem_write(0x1802c,struct.pack('<I',0))
 # Exact donor reset/enable/config sequence and its native capability decoder.
 u.emu_start(0x112f7,0x113a6,count=200)
 assert u.reg_read(UC_ARM_REG_PC)==0x113a6 and not m.record['errors']
 assert m.state==dict(ctrl=2,threshold=0x2000,irq_mask=0x80000000,irq_status=0,irq_enable=6,config=0x07fff004)
 assert struct.unpack('<IIII',u.mem_read(0x1807c,16))==(16,0x13,1,0)
 assert [a['value'] for a in m.record['accesses'] if a['operation']=='write' and a['offset']=='0xf80']==[1,0,2]
 for index in range(16):
  context=0x18000+65*index
  u.mem_write(context+0xb0,struct.pack('<I',0));u.mem_write(context+0xb4,struct.pack('<I',1));u.mem_write(context+0xbc,struct.pack('<I',0x1000));u.mem_write(context+0xc8,struct.pack('<I',0))
  u.reg_write(UC_ARM_REG_R0,0x18000);u.reg_write(UC_ARM_REG_R1,index);u.reg_write(UC_ARM_REG_LR,0x15001);u.reg_write(UC_ARM_REG_SP,0x20000)
  u.emu_start(0x11135,0x15000,count=300)
  assert u.reg_read(UC_ARM_REG_PC)==0x15000 and u.reg_read(UC_ARM_REG_SP)==0x20000
  assert m.pipes[index]==dict(ctrl=0x22,reset=0,irq_status=0,irq_enable=0x31)
 assert m.state['irq_mask']==0x8000ffff and not m.record['errors']
 cases.append(dict(mmu=mmu,original_donor_instructions=True,reset_enable_config_and_capability_decode_verified=True,original_pipe_initialization_cases=16))
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);m=BamControl()
m.write(u,0xf80,4,2,None);m.write(u,0xf9c,4,6,None);m.write(u,0xf90,4,0x80000000,None)
m.state['irq_status']=6;assert m.read(u,0xf8c,4,None)==0x80000000
m.write(u,0xf98,4,2,None);assert m.state['irq_status']==4
m.write(u,0xf98,4,4,None);assert m.read(u,0xf8c,4,None)==0
m.write(u,0xf80,4,1,None);assert m.state['ctrl']==1 and all(v==0 for k,v in m.state.items() if k!='ctrl')
m.write(u,0xf80,4,0,None)
guards=[]
for op,offset,size,value in [('write',0xf84,4,1),('write',0xf80,4,4),('write',0xf88,4,0x10000),('write',0xf9c,4,1),('write',0xf90,4,0x10000),('read',0xc,4,0),('read',0xf80,2,0),('read',0xf81,4,0),('write',0,4,0x40)]:
 before=copy.deepcopy(m.state)
 try:m.read(u,offset,size,None) if op=='read' else m.write(u,offset,size,value,None)
 except RuntimeError:pass
 else:raise AssertionError((op,offset,size,value))
 assert m.state==before;guards.append([op,offset,size,value])
# Public MMIO unmap/remap preserves state and replaces callbacks; no CPU state
# needs resetting. This also tests the exact upgrade used by the held worker.
v=Uc(UC_ARCH_ARM,UC_MODE_THUMB);v.mem_map(0x10000,4096);old=BamControl();old.state.update(ctrl=2,threshold=8192,config=0x07fff004)
v.mmio_map(BASE,4096,old.read,None,old.write,None);v.reg_write(UC_ARM_REG_R1,BASE+0xf80);v.reg_write(UC_ARM_REG_R0,0x1234)
v.mem_write(0x10000,bytes.fromhex('0b6801357047'));v.reg_write(UC_ARM_REG_LR,0x10101)
g=dict(u=v,bam_control_model=old,kernel_instruction_estimate=42,kernel_debug_events=[],out=dict(stop_reason='Kernel probe: Unmodeled BAM write/bits 0x4=0x1',bam_control_install=dict(mapped_page=hex(BASE))))
before=(v.reg_read(UC_ARM_REG_PC),v.reg_read(UC_ARM_REG_CPSR),v.reg_read(UC_ARM_REG_R0),bytes(v.mem_read(0x10000,4096)))
plan=dict(plan_id='fixture',checkpoint_instructions=42);apply_upgrade(g,plan)
assert before==(v.reg_read(UC_ARM_REG_PC),v.reg_read(UC_ARM_REG_CPSR),v.reg_read(UC_ARM_REG_R0),bytes(v.mem_read(0x10000,4096)))
assert g['bam_control_model'].state is old.state and g['bam_control_model'].profile is old.profile
assert apply_upgrade(g,plan) is None
v.emu_start(0x10001,0x10100,count=10);assert v.reg_read(UC_ARM_REG_R3)==2
Path('outputs/verification/bam-control-controls.json').write_text(json.dumps(dict(passed=True,native_donor_cases=cases,reset_and_write_one_to_clear_verified=True,negative_cases=guards,state_preserving_mmio_upgrade_verified=True,virtual_profile=m.profile,scope='Control and declared virtual capabilities only; no DMA transfers'),indent=2));print('Original donor BAM sequences passed direct/MMU; state-preserving MMIO upgrade, reset, IRQ W1C and guards passed')
