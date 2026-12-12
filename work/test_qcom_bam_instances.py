import sys,json
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from qcom_bam_control import BamControl,BASE
from qcom_bam_instances import BamInstances
from armv7_mmu import build_identity,install_cpu
import struct
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x803ae000,4096);u.mem_write(0x803ae2fe,bytes.fromhex('d5f8803f01347047'));u.reg_write(UC_ARM_REG_LR,0x803ae401)
primary=BamControl();u.mmio_map(BASE,8192,primary.read,None,primary.write,None)
g=dict(u=u,bam_control_model=primary,demand_ram=SimpleNamespace(ranges=((0x40000000,0x50000000),)),kernel_debug_events=[],faults=[],out={})
def old_invalid(cpu,access,address,size,value,data):g['faults'].append(dict(address=hex(address),pc=hex(cpu.reg_read(UC_ARM_REG_PC))));return False
u.hook_add(UC_HOOK_MEM_READ_UNMAPPED,old_invalid);manager=BamInstances(g,limit=3);u.hook_add(UC_HOOK_MEM_READ_UNMAPPED,manager.invalid)
for base in [0x12142000,0x12182000]:
 u.reg_write(UC_ARM_REG_R5,base);u.reg_write(UC_ARM_REG_R4,0);u.reg_write(UC_ARM_REG_R3,0xffffffff)
 u.emu_start(0x803ae2ff,0x803ae400,count=10)
 assert u.reg_read(UC_ARM_REG_R3)==0 and u.reg_read(UC_ARM_REG_R4)==1
 assert g['faults'][-1]['handled_by']=='bounded BAM initialization MMIO provisioning'
manager.models[0x12142000].state['ctrl']=2
assert manager.models[0x12182000].state['ctrl']==0 and primary.state['ctrl']==0
u.reg_write(UC_ARM_REG_R5,0x12502000)
try:u.emu_start(0x803ae2ff,0x803ae400,count=10)
except UcError as e:assert e.errno==UC_ERR_READ_UNMAPPED and 'instance limit' in manager.events[-1]['error']
else:raise AssertionError('Unbounded controller provisioning')
assert u.reg_read(UC_ARM_REG_PC)==0x803ae2fe and len(manager.models)==3
guards=[]
for access,size,pc,base in [(UC_MEM_WRITE_UNMAPPED,4,0x803ae2fe,0x12202000),(UC_MEM_READ_UNMAPPED,2,0x803ae2fe,0x12202000),(UC_MEM_READ_UNMAPPED,4,0x803ae300,0x12202000),(UC_MEM_READ_UNMAPPED,4,0x803ae2fe,0x14002000)]:
 u.reg_write(UC_ARM_REG_PC,pc|1);u.reg_write(UC_ARM_REG_R5,base);before=len(manager.models)
 assert manager.invalid(u,access,base+0xf80,size,0,None) is False and len(manager.models)==before;guards.append([access,size,hex(pc),hex(base)])
# Actual virtual-to-physical fault form, with the peripheral absent until the
# driver-identified invalid-read hook maps it and the native instruction retries.
v=Uc(UC_ARCH_ARM,UC_MODE_THUMB);v.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);v.mem_map(0x10000,0x50000);v.mem_map(0x803ae000,4096);v.mem_write(0x803ae2fe,bytes.fromhex('d5f8803f01347047'))
tables,_=build_identity([(0x10000,0x50000),(0x803ae000,4096),(0xffd07000,8192)],0x40000);v.mem_write(0x40000,tables)
l1=struct.unpack('<I',v.mem_read(0x40000+(0xffd07000>>20)*4,4))[0]
for page in [0,1]:v.mem_write((l1&~1023)+(((0xffd07000+page*4096)>>12)&255)*4,struct.pack('<I',0x12142000+page*4096|0x97))
primary=BamControl();v.mmio_map(BASE,8192,primary.read,None,primary.write,None);install_cpu(v,0x40000)
gg=dict(u=v,bam_control_model=primary,demand_ram=SimpleNamespace(ranges=((0x40000000,0x50000000),)),kernel_debug_events=[],faults=[],out={});mm=BamInstances(gg);v.hook_add(UC_HOOK_MEM_READ_UNMAPPED,mm.invalid)
v.reg_write(UC_ARM_REG_R5,0xffd07000);v.reg_write(UC_ARM_REG_R4,0);v.reg_write(UC_ARM_REG_LR,0x803ae401)
v.emu_start(0x803ae2ff,0x803ae400,count=10);assert v.reg_read(UC_ARM_REG_R3)==0 and v.reg_read(UC_ARM_REG_R4)==1 and 0x12142000 in mm.models
Path('outputs/verification/bam-instance-controls.json').write_text(json.dumps(dict(passed=True,native_demand_mmio_instances=3,mmu_physical_fault_and_retry=True,prior_false_hook_compatibility=True,independent_controller_state=True,instance_ceiling_stops_at_original_pc=True,rejected_init_events=guards,scope='Exact donor control-init hook only; virtual capabilities remain explicit'),indent=2));print('Native direct/MMU demand MMIO retry, independent state, old-hook compatibility and bounded rejection passed')
