import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from emulated_cycle_counter import EmulatedCycleCounter
import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x10000,0x10000);u.cpr_write(15,0,13,0,4,0,False,0x10013);now=[0];counter=EmulatedCycleCounter(clock=lambda:now[0]);calls=[]
def read(uc,address,size,user):uc.reg_write(UC_ARM_REG_R0,counter.read32());uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
def write(uc,address,size,user):counter.write32(uc.reg_read(UC_ARM_REG_R0));uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
u.hook_add(UC_HOOK_CODE,read,begin=base+0x1e1c,end=base+0x1e1c);u.hook_add(UC_HOOK_CODE,write,begin=base+0x1e44,end=base+0x1e44)
def run(rva,low=0,high=0):
 u.reg_write(UC_ARM_REG_R0,low);u.reg_write(UC_ARM_REG_R1,high);u.reg_write(UC_ARM_REG_LR,0x10801);u.reg_write(UC_ARM_REG_SP,0x1f000);u.emu_start(base+rva+1,0x10800,count=100);assert u.reg_read(UC_ARM_REG_PC)==0x10800
 return u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1)
assert run(0x1e0c)==(0,0);now[0]=2000;assert run(0x1e0c)==(10,0)
run(0x1e34,0xfffffffc,2);now[0]+=1000;assert run(0x1e0c)==(1,3)
assert struct.unpack('<II',u.mem_read(0x10ed8,8))==(1,3)
Path('outputs/driver-port/cpu-experiments/hal-counter-integration-tests.json').write_text(json.dumps(dict(passed=True,scope='Original HAL timestamp read/write helpers with a controlled CP15 counter model',checks=['Initial read','Clock advancement','Write/reset','32-bit wrap propagated to original 64-bit extension','Guest per-CPU counter state']),indent=2));print('Original HAL counter read/write and 64-bit wrap controls passed')
