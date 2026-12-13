import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA,debug_read
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import describe_mapping
size=8
code='a3e80210'
payload=bytes(range(size));cases=[]
def cpu(level,offset,thumb=False):
 first=0x800000 if level==2 else 0x8ff000;boundary=first+4096
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
 u.mem_map(0x10000,0x50000);u.mem_map(first,4096);u.mem_map(0xa00000,4096)
 u.mem_write(first,b'\xcc'*4096);u.mem_write(0xa00000,b'\xdd'*4096)
 tables,_=build_identity([(0x10000,0x50000),(first,4096)],0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000)
 l1=0x40000+(boundary>>20)*4
 if level==2:
  coarse=struct.unpack('<I',u.mem_read(l1,4))[0]&~1023;repair=coarse+((boundary>>12)&255)*4;value=0xa00000|NORMAL_WBWA
 else:
  repair=l1;value=0x45001;u.mem_write(0x45000,struct.pack('<I',0xa00000|NORMAL_WBWA))
 with open('work/cross_page_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
 u.mem_write(0x20000,vector);u.cpr_write(15,0,12,0,0,0,False,0x20000)
 s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
 u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00);u.cpr_write(15,0,1,0,2,0,False,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
 u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000)
 u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000)
 for i,r in enumerate([UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3]):u.reg_write(r,int.from_bytes(bytes(range(32))[i*8:i*8+8],'little'))
 u.reg_write(UC_ARM_REG_R1,int.from_bytes(payload[:4],'little'));u.reg_write(UC_ARM_REG_R12,int.from_bytes(payload[4:],'little'))
 u.mem_write(0x10000,bytes.fromhex(code+'7047'));u.reg_write(UC_ARM_REG_R3,first+offset);u.reg_write(UC_ARM_REG_R4,repair);u.reg_write(UC_ARM_REG_R5,value);u.reg_write(UC_ARM_REG_LR,0x10801)
 u._native_restartable_ram_ranges=((first,first+4096),)
 return u,first,boundary,repair,value
for level in [1,2]:
 for thumb in [False,True]:
  for offset in [v for v in [0xffc] if v+size>4096]:
   u,first,boundary,repair,value=cpu(level,offset,thumb);events=[]
   def intr(uc,n,data):
    assert n==4 and uc.reg_read(UC_ARM_REG_R3)==first+offset
    prefix=bytes(uc.mem_read(first+offset,4096-offset))
    before=(bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)),bytes(uc.mem_read(repair,4)))
    e=enter_translation_abort(uc,n);assert e and e['cross_page_store'] and e['fault_address']==hex(boundary)
    assert uc.cpr_read(15,0,6,0,0,0,False)==boundary
    assert uc.cpr_read(15,0,5,0,0,0,False)==((5 if level==1 else 7)|0x800)
    assert before==(bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)),bytes(uc.mem_read(repair,4)))
    e['observed_partial_prefix_hex']=prefix.hex();events.append(e)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
   assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10800
   assert u.reg_read(UC_ARM_REG_R3)==first+offset+size and u.reg_read(UC_ARM_REG_SP)==0x50000
   assert debug_read(u,first+offset,size)==payload
   left=bytearray(b'\xcc'*4096);right=bytearray(b'\xdd'*4096);prefix=4096-offset;left[offset:]=payload[:prefix];right[:size-prefix]=payload[prefix:]
   assert bytes(u.mem_read(first,4096))==left and bytes(u.mem_read(0xa00000,4096))==right
   assert b''.join(u.reg_read(r).to_bytes(8,'little') for r in [UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3])==bytes(range(32))
   cases.append(dict(level=level,thumb_vector=thumb,offset=offset,native_retry_all_bytes_and_writeback_correct=True,adapter_did_not_modify_memory_or_pte=True,noncontiguous_physical_pages=True,observed_partial_prefix_hex=events[0]['observed_partial_prefix_hex']))
guards=[]
for kind in ['no_ram_declaration','outside_ram','second_page_valid','first_page_permission','other_instruction']:
 u,first,boundary,repair,value=cpu(2,0xffc)
 if kind=='no_ram_declaration':del u._native_restartable_ram_ranges
 elif kind=='outside_ram':u._native_restartable_ram_ranges=((0x10000,0x60000),)
 elif kind=='second_page_valid':u.mem_write(repair,struct.pack('<I',value))
 elif kind=='second_page_permission':u.mem_write(repair,struct.pack('<I',(value&~0x230)|0x210))
 elif kind=='first_page_permission':u.mem_write(repair-4,struct.pack('<I',(first|NORMAL_WBWA)&~0x230|0x210))
 elif kind=='other_instruction':u.mem_write(0x10000,bytes.fromhex('21f90d08'));u.reg_write(UC_ARM_REG_R1,first+0xffe)
 u.reg_write(UC_ARM_REG_PC,0x10001);before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x40000,0x10000)))
 assert enter_translation_abort(u,4) is None
 assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x40000,0x10000)));guards.append(kind)
permission_cases=[]
for thumb in (False,True):
 for offset in [v for v in (0xffc,) if v+size>4096]:
  u,first,boundary,repair,value=cpu(2,offset,thumb);u.mem_write(repair,struct.pack('<I',(value&~0x230)|0x210));events=[]
  def permission_intr(uc,n,data):
   before=(bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)),bytes(uc.mem_read(repair,4)))
   e=enter_translation_abort(uc,n);assert e and e['fault_kind']=='permission' and e['cross_page_store'] and e['status']==0x80f and e['fault_address']==hex(boundary)
   assert before==(bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)),bytes(uc.mem_read(repair,4)));events.append(e)
  u.hook_add(UC_HOOK_INTR,permission_intr);u.emu_start(0x10001,0x10800,count=100)
  assert len(events)==1 and debug_read(u,first+offset,size)==payload and u.reg_read(UC_ARM_REG_R3)==first+offset+size
  permission_cases.append(dict(thumb_vector=thumb,offset=offset,guest_permission_repair_and_full_retry=True))
u,first,*_=cpu(2,0xffc);p=describe_mapping(u,first+0xffc,True,8);assert p['preview_bytes']==4
Path(f'outputs/verification/cross-page-stmia-controls-20261213.json').write_text(json.dumps(dict(passed=True,native_cases=cases,permission_cases=permission_cases,fail_closed_guards=guards,page_bounded_preview=True,scope='Exact STMIA.W r3!, {r1,r12} only; other partial transfers remain unsupported'),indent=2));print('Native cross-page STMIA stores verified; noncontiguous pages, partial prefix, guest repair, guards and writeback passed')
