"""Narrow offline ARM translation/permission-abort delivery, never a memory-access bypass.

Proven short-descriptor translation/permission faults and mandatory LDREX alignment
faults are delivered. The exact VST1.8 store may replay a partial prefix only
in explicitly declared ordinary RAM; other partial transfers are rejected.
"""
import struct,importlib
import live_kernel_runtime
# Explicit adapter reload also refreshes the host controller through stable
# function identities. This changes no CPU/model state; guarded host-limit plans
# are applied by its reload endpoint, never inside architectural abort delivery.
importlib.reload(live_kernel_runtime)
import arm_vector_observer
import retry_hook_lifecycle
# This dependency has no global CPU/device state; refresh its instrumentation
# together with the abort adapter during an explicit stateless live reload.
importlib.reload(arm_vector_observer)
importlib.reload(retry_hook_lifecycle)
from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SPSR,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7
from armv7_mmu import debug_read
import arm_prefetch_access
importlib.reload(arm_prefetch_access)
from arm_prefetch_access import prefetch_access
from arm_fault_diagnostics import decode_access,describe_mapping
REGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7]

def translation_fault(u,address):
 sctlr=u.cpr_read(15,0,1,0,0,0,False);control=u.cpr_read(15,0,2,0,2,0,False)
 if not sctlr&1 or sctlr&(1<<25) or control&(1<<31):return None
 # FCSE modifies low virtual addresses before table lookup; not modeled here.
 if address<0x02000000 and u.cpr_read(15,0,13,0,0,0,False):return None
 n=control&7;which=1 if n and address>>(32-n) else 0
 if control&(1<<(5 if which else 4)):return None
 alignment=14 if which else 14-n
 ttbr=u.cpr_read(15,0,2,0,which,0,False)&~((1<<alignment)-1)
 entry=ttbr+((address>>20)&((1<<(12 if which else 12-n))-1))*4
 first=struct.unpack('<I',u.mem_read(entry,4))[0]
 if first&3==0:return dict(status=5,first_descriptor=hex(first),first_address=hex(entry))
 if first&3!=1:return None
 domain=(first>>5)&15
 if (u.cpr_read(15,0,3,0,0,0,False)>>(domain*2))&3!=1:return None
 second_address=(first&0xfffffc00)+((address>>12)&255)*4
 second=struct.unpack('<I',u.mem_read(second_address,4))[0]
 if second&3:return None
 return dict(status=7|(domain<<4),first_descriptor=hex(first),first_address=hex(entry),second_descriptor=hex(second),second_address=hex(second_address))

def permission_fault(u,address,write):
 mapping=describe_mapping(u,address,write,1)
 if mapping.get('kind')!='permission' or mapping.get('domain_access')!=1 or mapping.get('ap')==4:return None
 level=mapping['level'];domain=mapping['domain']
 return dict(status=(15 if level==2 else 13)|(domain<<4),fault_kind='permission',level=level,ap=mapping['ap'],domain=domain,**{k:mapping[k] for k in ('first_descriptor','first_address','second_descriptor','second_address') if k in mapping})

def enter_translation_abort(u,number):
 if number not in (3,4):return None
 old=u.reg_read(UC_ARM_REG_CPSR);pc=u.reg_read(UC_ARM_REG_PC)
 if (not old&32 and number!=3) or old&((0x3f<<10)|(3<<25)) or old&31==0x17:return None
 if number==3 and not old&32 and pc&3:return None
 access=prefetch_access(u) if number==3 else decode_access(u)
 if access is None:return None
 address=int(access['address'],16)
 misaligned=False if number==3 else bool(address&(access.get('alignment',access['size'])-1))
 # With SCTLR.A clear, ordinary scalar byte/halfword/word accesses can be
 # unaligned. A missing second page is a translation fault, not alignment.
 unaligned_scalar=access['size']<=4 and not access.get('exclusive') and not u.cpr_read(15,0,1,0,0,0,False)&2
 if misaligned and unaligned_scalar:misaligned=False
 if misaligned and not access.get('exclusive'):return None
 # Multi-transfer faults normally require one page. Exact supported stores can
 # restart across a valid ordinary-RAM prefix and a proven invalid next page:
 # replaying a partial prefix is idempotent, with native writeback on success.
 crossed=(address&4095)+access['size']>4096
 fault_address=address
 if crossed:
  vector_store=access['instruction'] in ('03f90d02','03f90d0a','03f90d07','03f90f02','c8e90232','a3e80210') and access['write']
  vector_load=access['instruction'] in ('21f90d02','21f90d07','21f90d0a','a1f90d01') and not access['write']
  if not (vector_store or vector_load or unaligned_scalar or number==3 and access.get('cross_page_thumb32')) or address+access['size']>1<<32:return None
  prefix=4096-(address&4095);mapping=describe_mapping(u,address,access['write'],1)
  if mapping['kind']!='valid_translation':return None
  physical=int(mapping['physical_address'],16)
  ranges=getattr(u,'_native_restartable_ram_ranges',())
  if not any(a<=physical and physical+prefix<=b for a,b in ranges):return None
  if not any(a<=physical and physical+prefix-1<=b for a,b,p in u.mem_regions()):return None
  fault_address=address+prefix
  fault=translation_fault(u,fault_address) or (permission_fault(u,fault_address,access['write']) if number!=3 else None)
  if fault is None:return None
  fault.setdefault('fault_kind','translation')
  if number==3:fault['cross_page_instruction_fetch']=True
  fault.update(cross_page_store=bool(access['write']),cross_page_access=True,possible_partial_prefix_bytes=prefix,prefix_physical_address=hex(physical),restart_scope='Supported transfer in declared ordinary RAM; guest repairs the second-page fault and retries natively')
 else:fault=dict(status=1,fault_kind='alignment',expected_resume='guest exception dispatch; no original-instruction retry required') if misaligned else (translation_fault(u,address) or permission_fault(u,address,access['write']))
 if fault is None:return None
 if not misaligned:fault.setdefault('fault_kind','translation')
 retry_hook_lifecycle.enable_retry_retirement(u)
 sctlr=u.cpr_read(15,0,1,0,0,0,False)
 vector=(0xffff0000 if sctlr&(1<<13) else u.cpr_read(15,0,12,0,0,0,False)&~31)+(0x0c if number==3 else 0x10)
 thumb=bool(sctlr&(1<<30))
 new=(old&~(0x3f|(0x3f<<10)|(3<<25)|(1<<24)|(1<<9)))|0x17|0x80|0x100
 if thumb:new|=32
 if sctlr&(1<<25):new|=1<<9
 # Cortex-A8 IFSR[9:4] are SBZ (ARM DDI 0344, c5 IFSR); unlike
 # DFSR, the instruction fault register does not carry the domain field.
 status=(fault['status']&15) if number==3 else fault['status']|((1<<11) if access['write'] else 0)
 u.cpr_write(15,0,5,0,1 if number==3 else 0,0,False,status);u.cpr_write(15,0,6,0,2 if number==3 else 0,0,False,fault_address)
 u.reg_write(UC_ARM_REG_CPSR,new);u.reg_write(UC_ARM_REG_SPSR,old);u.reg_write(UC_ARM_REG_LR,(pc+(4 if number==3 else 8))&0xffffffff);u.reg_write(UC_ARM_REG_PC,vector|int(thumb))
 event=dict(fault,status=status,exception=number,instruction=access['instruction'],access=access,fault_pc=hex(pc),fault_address=hex(fault_address),vector=hex(vector),saved_cpsr=hex(old),scope='Native guest abort delivery; no PTE repair, load data or self-test result fabricated')
 if access.get('vector_registers') and not access['write']:
  arm_vector_observer.observe_vector_load(u,event,debug_read)
 return event
