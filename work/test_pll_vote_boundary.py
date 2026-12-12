import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from donor_gcc_config import GccConfig
from qcom_tsens import Tsens
m=GccConfig(Tsens(lambda:0,0,0xff00ff00,[114]*10))
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced2c,struct.pack('<I',0x900000));u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o),None,lambda u,o,s,v,d:m.write(o,v),None);u.reg_write(UC_ARM_REG_SP,0x30000)
before=dict(m.pll_model.values)
try:u.emu_start(0x41c61b,0x10000,count=1000);raise AssertionError('Native PLL8 vote silently succeeded')
except RuntimeError as e:assert 'timed activation backend' in str(e),str(e)
assert u.reg_read(UC_ARM_REG_R1)==0x100 and m.pll_model.record['errors'][-1]['value']==0x100
assert before==m.pll_model.values and m.read(0x3158)==0 and m.read(0x34c0)==0
for off in (0x3204,0x3304,0x3404):
 m.write(off,0x400000);assert m.read(off)==0x400000;m.write(off,0)
 try:m.write(off,0x80000000);raise AssertionError('Unsupported HFPLL config accepted')
 except RuntimeError:pass
print('PASS: original donor PLL8 vote requests bit8; rejected before status poll; zero PLL parameters/votes/lock preserved; three HFPLL config latches bounded')
