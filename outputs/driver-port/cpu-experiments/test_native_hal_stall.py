import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from qcom_timer_model import QcomTimerBank
import pefile
from unicorn import *
from unicorn.arm_const import *
results=[]
for advance in [False,True]:
 h=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');q=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HalExtQ8660Timers.dll');hb=h.OPTIONAL_HEADER.ImageBase;qb=q.OPTIONAL_HEADER.ImageBase
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
 for pe in [h,q]:
  image=pe.get_memory_mapped_image();u.mem_map(pe.OPTIONAL_HEADER.ImageBase,(len(image)+4095)&~4095);u.mem_write(pe.OPTIONAL_HEADER.ImageBase,image)
 u.mem_map(0x10000,0x10000);u.mem_map(0x2000000,0x2000);u.mem_map(QcomTimerBank.BASE,4096);now=[0];bank=QcomTimerBank(lambda:now[0])
 def wr(a,v):u.mem_write(a,struct.pack('<I',v))
 desc=0x2000000;context=desc+4096;wr(desc+0x3c,context);wr(desc+0x58,qb+0x11c9);wr(desc+0x80,6750000);wr(desc+0x9c,32);wr(qb+0x3120,QcomTimerBank.BASE);u.mem_write(context,struct.pack('<3I',2,0,9))
 def read(uc,kind,address,size,value,user):
  if advance:now[0]+=200000
  uc.mem_write(address,struct.pack('<I',bank.read32(address-QcomTimerBank.BASE)))
 u.hook_add(UC_HOOK_MEM_READ,read,begin=QcomTimerBank.BASE,end=QcomTimerBank.BASE+4095)
 def hint(uc,address,size,user):uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
 for rva in [0x8cb8,0x8d1a]:u.hook_add(UC_HOOK_CODE,hint,begin=hb+rva,end=hb+rva)
 u.reg_write(UC_ARM_REG_R0,desc);u.reg_write(UC_ARM_REG_R1,0);u.reg_write(UC_ARM_REG_R2,100);u.reg_write(UC_ARM_REG_R3,0);u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(hb+0x8c19,0x10800,count=100000)
 returned=u.reg_read(UC_ARM_REG_PC)==0x10800;assert returned==advance
 if returned:assert u.reg_read(UC_ARM_REG_SP)==0x1f000
 results.append(dict(advancing_mmio=advance,original_stall_returned=returned,counter_reads=bank.reads,pc=hex(u.reg_read(UC_ARM_REG_PC))))
Path('outputs/driver-port/cpu-experiments/native-hal-stall-tests.json').write_text(json.dumps(dict(passed=True,scope='Original HAL stall and original Qualcomm callback; frozen-clock negative control versus advancing MMIO, no whole-routine return spoofing',cases=results),indent=2));print(json.dumps(results,indent=2))
