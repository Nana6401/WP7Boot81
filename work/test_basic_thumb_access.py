import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import diagnose_access
with open('work/access_forms.o','rb') as f:
 elf=ELFFile(f);text=elf.get_section_by_name('.text').data();forms=[(s.name,text[(s['st_value']&~1):(s['st_value']&~1)+s['st_size']]) for s in elf.get_section_by_name('.symtab').iter_symbols() if s['st_info']['type']=='STT_FUNC']
results=[]
for name,code in forms:
 observed=name=='str_observed';effective=0x800008 if observed else 0x800004
 mnemonic=name.split('_')[0];write=mnemonic.startswith('str');size=1 if mnemonic.endswith('b') else (2 if mnemonic.endswith('h') else 4);signed=mnemonic in ('ldrsb','ldrsh')
 for level in [1,2]:
  for thumb in [False,True]:
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);initial=struct.pack('<I',0x89ab80a5);u.mem_write(effective,initial)
   tables,_=build_identity([(0x10000,0x50000)]+([(0x801000,4096)] if level==2 else []),0x40000);u.mem_write(0x40000,tables);u.mem_write(0x10000,code)
   with open('work/abort_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
   u.mem_write(0x20000,vector);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000)
   u.reg_write(UC_ARM_REG_R0,0x800000);u.reg_write(UC_ARM_REG_R2,1 if name.endswith('_wide_reg') else 4);u.reg_write(UC_ARM_REG_R3,0x11223344);u.reg_write(UC_ARM_REG_LR,0x10801);events=[]
   if observed:u.reg_write(UC_ARM_REG_R3,0x800000);u.reg_write(UC_ARM_REG_R5,1);u.reg_write(UC_ARM_REG_R7,0x11223344)
   def intr(uc,n,data):
    d=diagnose_access(uc,n);assert d['mapping']['kind']=='translation';event=enter_translation_abort(uc,n);assert event;events.append(event)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
   assert len(events)==1,(name,level,thumb)
   e=events[0];assert e['access']['size']==size and e['access']['write']==write and e['fault_address']==hex(effective)
   assert e['status']==((5 if level==1 else 7)|(0x800 if write else 0))
   if write:assert bytes(u.mem_read(effective,4))==struct.pack('<I',0x11223344)[:size]+initial[size:]
   else:
    expected=int.from_bytes(initial[:size],'little',signed=signed)&0xffffffff;assert u.reg_read(UC_ARM_REG_R3)==expected,(name,hex(u.reg_read(UC_ARM_REG_R3)),hex(expected));assert bytes(u.mem_read(effective,4))==initial
   assert u.reg_read(UC_ARM_REG_R0)==0x800000 and u.reg_read(UC_ARM_REG_R2)==(1 if name.endswith('_wide_reg') else 4)
   assert u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_SP)==0x50000 and u.reg_read(UC_ARM_REG_CPSR)&255==0x73
   if observed:assert u.reg_read(UC_ARM_REG_R3)==0x800000
   results.append(dict(form=name,level=level,thumb_vector=thumb,native_repair_retry=True,signed=signed,write=write,size=size))
Path('outputs/verification/basic-thumb-access-controls.json').write_text(json.dumps(dict(passed=True,forms=len(forms),native_cases=len(results),cases=results),indent=2));print('Verified',len(forms),'assembled forms across',len(results),'native handler repair/retry cases')
