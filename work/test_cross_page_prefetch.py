import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA
from arm_data_abort import enter_translation_abort
cases=[]
for thumb in (False,True):
 for mode in (0x70,0x73):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_map(0xa00000,4096)
  u.mem_write(0x800ffe,bytes.fromhex('40f2'));u.mem_write(0xa00000,bytes.fromhex('4f0700bf'))
  tables,_=build_identity([(0x10000,0x50000),(0x800000,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40020,4))[0];repair=(first&~1023)+4;value=0xa00000|NORMAL_WBWA
  vectors=[]
  for stem in ('prefetch_vector_','cross_page_vector_'):
   with open('work/'+stem+('thumb' if thumb else 'arm')+'.o','rb') as f:vectors.append(ELFFile(f).get_section_by_name('.text').data())
  pre,cross=vectors;u.mem_write(0x20000,pre[:0x40]+cross[0x40:-4]+pre[-4:]);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
  u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,mode);u.reg_write(UC_ARM_REG_SP,0x50000);u.reg_write(UC_ARM_REG_R4,repair);u.reg_write(UC_ARM_REG_R5,value);u._native_restartable_ram_ranges=((0x800000,0x801000),)
  events=[]
  def intr(uc,n,data):
   assert n==3;before=bytes(uc.mem_read(repair,4));e=enter_translation_abort(uc,n);assert e and e['cross_page_instruction_fetch'] and e['fault_address']=='0x801000' and e['fault_pc']=='0x800ffe';assert before==bytes(uc.mem_read(repair,4));assert uc.cpr_read(15,0,6,0,2,0,False)==0x801000;assert uc.reg_read(UC_ARM_REG_LR)==0x801002;events.append(e)
  u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x800fff,0x801004,count=100);assert len(events)==1 and u.reg_read(UC_ARM_REG_R7)==79 and u.reg_read(UC_ARM_REG_PC)==0x801004
  u.reg_write(UC_ARM_REG_PC,0x800fff);assert enter_translation_abort(u,3) is None
  cases.append(dict(thumb_vector=thumb,user_mode=mode==0x70,guest_only_pte_repair=True,ifAR_second_half=True,lr_abt_original_pc_plus4=True,instruction_retried_natively=True))
Path('outputs/verification/cross-page-prefetch-4b-tests.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2));print('PASS:4 native Thumb32 cross-page prefetch retries through ARM/Thumb guest handlers; correct IFAR/LR and no host PTE repair')

guards=[]
for kind in ('no_ram','prefix_xn','coarse_pxn','prefix_thumb16','mmio_prefix','write_execute_never'):
 u.mem_write(repair,b'\0'*4);u.mem_write(0x800ffe,bytes.fromhex('40f2'));coarse=first&~1023;original=bytes(u.mem_read(coarse,4));l1=bytes(u.mem_read(0x40020,4));s=u.cpr_read(15,0,1,0,0,0,False);u._native_restartable_ram_ranges=((0x800000,0x801000),);u._checkpoint_mmio={}
 if kind=='no_ram':u._native_restartable_ram_ranges=()
 elif kind=='prefix_xn':u.mem_write(coarse,(int.from_bytes(original,'little')|1).to_bytes(4,'little'))
 elif kind=='coarse_pxn':u.mem_write(0x40020,(int.from_bytes(l1,'little')|4).to_bytes(4,'little'))
 elif kind=='prefix_thumb16':u.mem_write(0x800ffe,bytes.fromhex('00bf'))
 elif kind=='mmio_prefix':u._checkpoint_mmio={(0x800000,0x801000):None}
 elif kind=='write_execute_never':u.cpr_write(15,0,1,0,0,0,False,s|(1<<19))
 u.reg_write(UC_ARM_REG_PC,0x800fff);assert enter_translation_abort(u,3) is None;guards.append(kind)
 u.mem_write(coarse,original);u.mem_write(0x40020,l1);u.cpr_write(15,0,1,0,0,0,False,s)
print('PASS: cross-fetch guards',guards)
