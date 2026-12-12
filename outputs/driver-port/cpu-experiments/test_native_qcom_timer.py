import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from qcom_timer_model import QcomTimerBank
import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HalExtQ8660Timers.dll');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x2000000,4096);u.mem_map(QcomTimerBank.BASE,4096);u.mem_map(0x10000,0x10000)
now=[0];bank=QcomTimerBank(lambda:now[0]);u.mem_write(base+0x3120,struct.pack('<I',QcomTimerBank.BASE));u.mem_write(0x2000000,struct.pack('<3I',2,0,9));reads=[]
def access(uc,kind,address,size,value,user):
 assert size==4
 offset=address-QcomTimerBank.BASE
 if kind==UC_MEM_READ:
  value=bank.read32(offset);uc.mem_write(address,struct.pack('<I',value));reads.append(dict(offset=hex(offset),value=value))
 else:bank.write32(offset,value)
u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access,begin=QcomTimerBank.BASE,end=QcomTimerBank.BASE+4095)
def run():
 u.reg_write(UC_ARM_REG_R0,0x2000000);u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(base+0x11c9,0x10800,count=100);assert u.reg_read(UC_ARM_REG_PC)==0x10800
 return u.reg_read(UC_ARM_REG_R0)|(u.reg_read(UC_ARM_REG_R1)<<32)
assert run()==0;now[0]=1000000;assert run()==6750
bank.dgt.value=0xfffffffc;bank.dgt.epoch=now[0];now[0]+=1000;assert run()==2
# Exercise the original synchronized double-read branch as well.
u.mem_write(0x2000004,struct.pack('<I',1));assert run()==2
Path('outputs/driver-port/cpu-experiments/native-qcom-timer-tests.json').write_text(json.dumps(dict(passed=True,scope='Original donor callback instructions with controlled MMIO counter; no whole-function return spoofing',checks=['Native counter read','6.75 MHz progression','32-bit wrap','Native synchronized read branch'],physical_reads=reads),indent=2));print('Native Qualcomm callback advances, wraps and returns through both read paths')
