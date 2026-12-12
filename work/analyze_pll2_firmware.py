"""Read-only donor evidence plus isolated execution of its original PLL programmer."""
import sys,struct,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
import pefile
from unicorn import *
from unicorn.arm_const import *
from gcc_disabled_pll import DisabledPllBank
folder=ROOT/'outputs/extracted/lumia520-uefi'
clock=next(folder.rglob('ClockDxeDriver.efi'));dal=next(folder.rglob('DALConfig.efi'))
c=clock.read_bytes();d=dal.read_bytes();pe=pefile.PE(data=c)
# Preserve exact declared section positions. pefile's alignment adjustment shifts
# this donor's .data by12 bytes; its literal pointers use the declared RVAs.
image=bytearray(pe.OPTIONAL_HEADER.SizeOfImage)
for sec in pe.sections:image[sec.VirtualAddress:sec.VirtualAddress+sec.SizeOfRawData]=c[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
word=lambda b,o:struct.unpack_from('<I',b,o)[0]
from mmcc_disabled_pll import MmccDisabledPll
from mmcc_pll2 import Pll2
from instruction_clock import InstructionClock
source_id=word(d,0x304c);params=list(struct.unpack_from('<8I',d,0x3050));rate=word(d,0x3070)
assert source_id==12 and params==[2,1,1,1,29,17,27,0] and rate==800000000
mode_table=word(c,0xc218);config_table=word(c,0xc220);index=2
assert word(c,mode_table+8)==0x31c and word(c,config_table+8)==0x32c
bank=MmccDisabledPll();clock_model=InstructionClock();model=Pll2(bank,clock_model.now)
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0,(len(image)+4095)&~4095);u.mem_write(0,bytes(image));u.mem_map(0x200000,0x30000)
u.mmio_map(0x4000000,4096,lambda u,o,s,d:model.access(o),None,lambda u,o,s,v,d:model.access(o,True,v),None)
def gcc_read(u,o,s,d):
 assert o==0x3420 and s==4;return 4 if model.access(0x334)&0x10000 else 0
u.mmio_map(0x900000,0x4000,gcc_read,None,lambda *a:(_ for _ in ()).throw(RuntimeError('Unexpected GCC write')),None)
u.mem_write(mode_table+8,struct.pack('<I',0x400031c));u.mem_write(config_table+8,struct.pack('<I',0x400032c));u.mem_write(0x210000,d[0x3050:0x3070]);u.reg_write(UC_ARM_REG_R0,12);u.reg_write(UC_ARM_REG_R1,0x210000);u.reg_write(UC_ARM_REG_SP,0x220000);u.reg_write(UC_ARM_REG_LR,0x1f000)
u.emu_start(0xbff0,0x1f000,count=2000);assert u.reg_read(UC_ARM_REG_PC)==0x1f000
assert all(bank.values[o]==v for o,v in __import__('mmcc_pll2').PARAMS.items())
# The original firmware enable routine calls its microsecond delay service.
# Model that environment service in this fixture; retain its lock polling.
u.mem_write(0x11cd8,struct.pack('<I',0x900000))
def firmware_delay(u,address,size,data):
 if address==0x57b8:
  clock_model.advance_wait(u.reg_read(UC_ARM_REG_R0)*1000);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,firmware_delay,begin=0x57b8,end=0x57b8)
u.reg_write(UC_ARM_REG_R0,12);u.reg_write(UC_ARM_REG_SP,0x220000);u.reg_write(UC_ARM_REG_LR,0x1f000)
u.emu_start(0xc43c,0x1f000,count=2000);assert u.reg_read(UC_ARM_REG_PC)==0x1f000 and model.hz()==800000000
report=dict(clock_file=str(clock),clock_sha256=hashlib.sha256(c).hexdigest(),dal_file=str(dal),dal_sha256=hashlib.sha256(d).hexdigest(),source_id=12,parameters=params,nominal_hz=rate,programmer_rva='0xbff0',enable_rva='0xc43c',delay_service_modeled=True,mode_writes=[e for e in model.record['events'] if e['offset']=='0x31c'],registers={hex(o):bank.values[o] for o in [0x31c,0x320,0x324,0x328,0x32c]},isolated_native_routines_passed=True,scope='Original donor configuration/enable routines in an isolated virtual fixture; timer service and PLL behavior modeled, not physical measurements')
(ROOT/'outputs/verification/pll2-firmware-20261124.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
