from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image()
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image)
u.mem_map(0x2000000,4096);u.mem_map(0x3000000,4096);u.mem_map(0x10000,4096)
results=[]
for index in [0,1,2,17,18]:
 u.mem_write(0x2000000,bytes(16))
 for reg,value in [(UC_ARM_REG_R0,index),(UC_ARM_REG_R1,0x2000000),(UC_ARM_REG_R2,0x2000004),(UC_ARM_REG_R3,0x2000008),(UC_ARM_REG_SP,0x3000ff0),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
 u.emu_start(base+0x55e1,0x10000,count=5000)
 assert u.reg_read(UC_ARM_REG_PC)==0x10000
 values=struct.unpack('<3I',u.mem_read(0x2000000,12));results.append(dict(index=index,result=u.reg_read(UC_ARM_REG_R0),values=[hex(v) for v in values]))
print(json.dumps(results,indent=2));Path('outputs/driver-port/uart/legacy-device-selector.json').write_text(json.dumps(dict(scope='Original CE UART helper RVA 0x55e0 executed with synthetic output buffers, no hardware access',results=results),indent=2))
