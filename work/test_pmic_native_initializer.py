"""Run the donor's unmodified PMIC table initializer in an isolated CPU."""
import sys,hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'work/analysis-deps')]
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_R0

def main():
 path=ROOT/'outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/qcpmic8930.sys'
 raw=path.read_bytes();pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
 assert base==0x400000
 results=[]
 for index in (0,1):
  u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.mem_map(base,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
  u.mem_write(base,pe.get_memory_mapped_image());u.mem_map(0x100000,0x10000)
  table=base+0x3bfe0;initial=bytes(u.mem_read(table,0x1e8));assert not any(initial)
  u.reg_write(UC_ARM_REG_SP,0x10f000);u.reg_write(UC_ARM_REG_LR,0x100001);u.reg_write(UC_ARM_REG_R0,index)
  u.emu_start(base+0x1408c+1,0x100000,count=1000)
  assert u.reg_read(UC_ARM_REG_PC)==0x100000,'Initializer did not return within budget'
  current=bytes(u.mem_read(table,0x1e8));entry=current[index*0xf4:(index+1)*0xf4]
  callback=struct.unpack_from('<I',entry,0xc)[0];assert callback==base+0x16ff5
  other=current[(1-index)*0xf4:(2-index)*0xf4];assert not any(other),'Initializer changed other PMIC entry'
  callbacks=struct.unpack('<40I',entry[:0xa0]);assert all(base+0x1000<=x<base+0x2651d and x&1 for x in callbacks)
  results.append({'index':index,'callback_rva':hex(callback-base),'callbacks_populated':len(callbacks),'other_entry_unchanged':True})
 out={'passed':True,'driver_sha256':hashlib.sha256(raw).hexdigest(),'initializer_rva':'0x1408c','results':results,'scope':'Isolated unmodified donor code only; no live checkpoint mutation, hardware backend or successful PMIC initialization inferred'}
 (ROOT/'outputs/verification/pmic-native-initializer-5250m.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
