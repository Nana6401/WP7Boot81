from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import diagnose_access
payload=bytes(range(32));cases=[]
def cpu(ranges):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,b'\xcc'*4096)
 tables,_=build_identity([(0x10000,0x50000)]+ranges,0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000)
 u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00);u.cpr_write(15,0,1,0,2,0,False,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
 for i,reg in enumerate([UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3]):u.reg_write(reg,int.from_bytes(payload[i*8:i*8+8],'little'))
 u.mem_write(0x10000,bytes.fromhex('03f90d027047'));return u
for level in [1,2]:
 for thumb in [False,True]:
  for offset in [0,1,0xfe0]:
   u=cpu([(0x801000,4096)] if level==2 else [])
   with open('work/abort_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
   u.mem_write(0x20000,vector);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000);u.reg_write(UC_ARM_REG_R3,0x800000+offset);u.reg_write(UC_ARM_REG_LR,0x10801);events=[]
   def intr(uc,n,data):
    assert n==4 and uc.reg_read(UC_ARM_REG_R3)==0x800000+offset
    event=enter_translation_abort(uc,n);assert event and event['access']['value']==int.from_bytes(payload,'little');events.append(event)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
   assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R3)==0x800020+offset
   expected=bytearray(b'\xcc'*4096);expected[offset:offset+32]=payload;assert bytes(u.mem_read(0x800000,4096))==expected
   assert u.reg_read(UC_ARM_REG_SP)==0x50000 and events[0]['status']==((5 if level==1 else 7)|0x800)
   cases.append(dict(level=level,thumb_vector=thumb,offset=offset,native_vector_retry_and_writeback=True,all_32_bytes_and_neighbors_verified=True))
u=cpu([(0x800000,4096)]);u.reg_write(UC_ARM_REG_R3,0x800ff0);events=[]
def partial(uc,n,data):
 assert n==4 and uc.reg_read(UC_ARM_REG_R3)==0x800ff0 and bytes(uc.mem_read(0x800ff0,16))==payload[:16]
 assert enter_translation_abort(uc,n) is None;events.append(n);uc.emu_stop()
u.hook_add(UC_HOOK_INTR,partial);u.emu_start(0x10001,0x10800,count=10);assert len(events)==1
Path('outputs/verification/neon-store-translation-controls.json').write_text(json.dumps(dict(passed=True,native_cases=cases,cross_page_native_partial_store_rejected=True,scope='Exact donor memcpy VST1.8 d0-d3 writeback form; other vector instructions not modeled'),indent=2));print('12 native NEON store repair/retry cases passed; cross-page partial transfer rejected')
