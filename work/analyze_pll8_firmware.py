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
source_id=word(d,0x30dc);params=list(struct.unpack_from('<8I',d,0x30e0));rate=word(d,0x3100)
assert source_id==18 and params==[2,0,1,1,14,2,9,3] and rate==384000000
mode_table=word(c,0xc218);config_table=word(c,0xc220);index=source_id-10
assert word(c,mode_table+index*4)==0x3140 and word(c,config_table+index*4)==0x3154
bank=DisabledPllBank();u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0,(len(image)+4095)&~4095);u.mem_write(0,bytes(image));u.mem_map(0x200000,0x30000)
u.mmio_map(0x900000,0x4000,lambda u,o,s,d:bank.read(o),None,lambda u,o,s,v,d:bank.write(o,v),None)
# Model the HAL's normal address-mapping setup in this isolated fixture only.
u.mem_write(mode_table+index*4,struct.pack('<I',0x903140));u.mem_write(config_table+index*4,struct.pack('<I',0x903154));u.mem_write(0x210000,d[0x30e0:0x3100]);u.reg_write(UC_ARM_REG_R0,source_id);u.reg_write(UC_ARM_REG_R1,0x210000);u.reg_write(UC_ARM_REG_SP,0x220000);u.reg_write(UC_ARM_REG_LR,0x1f000)
u.emu_start(0xbff0,0x1f000,count=2000);assert u.reg_read(UC_ARM_REG_PC)==0x1f000
actual={hex(o):bank.values[o] for o in (0x3140,0x3144,0x3148,0x314c,0x3154)}
assert actual=={'0x3140':0x4800,'0x3144':0x3100e,'0x3148':2,'0x314c':9,'0x3154':0xc00000},actual
assert 27000000*(14*9+2)//9==rate and bank.read(0x3158)==0
configured=dict(actual)
u.reg_write(UC_ARM_REG_R0,source_id);u.reg_write(UC_ARM_REG_R1,7);u.reg_write(UC_ARM_REG_SP,0x220000);u.reg_write(UC_ARM_REG_LR,0x1f000)
u.emu_start(0xbe6c,0x1f000,count=500);assert u.reg_read(UC_ARM_REG_PC)==0x1f000
actual={hex(o):bank.values[o] for o in (0x3140,0x3144,0x3148,0x314c,0x3154)}
assert actual['0x3140']==0x104800 and bank.read(0x3158)==0
report=dict(clock_file=str(clock),clock_sha256=hashlib.sha256(c).hexdigest(),dal_file=str(dal),dal_sha256=hashlib.sha256(d).hexdigest(),dal_source_id=source_id,parameter_file_offset='0x30e0',frequency_file_offset='0x3100',parameters=params,reference_hz=27000000,nominal_hz=rate,native_programmer_rva='0xbff0',mode_table_rva=hex(mode_table),config_table_rva=hex(config_table),registers=actual,configuration_before_fsm=configured,native_fsm_arm_rva='0xbe6c',native_fsm_command=7,isolated_original_arm_programmer_passed=True,pll_locked=False,scope='Donor firmware configuration evidence; original program executed in isolated fixture; live checkpoint unchanged; no physical PLL measurement')
(ROOT/'outputs/verification/pll8-donor-firmware-20261123.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
