"""Describe a Thumb fetch that may span two virtual pages, without repair."""
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR

def prefetch_access(u):
 from arm_fault_diagnostics import describe_mapping
 pc=u.reg_read(UC_ARM_REG_PC);width=2 if u.reg_read(UC_ARM_REG_CPSR)&32 else 4;out=dict(pc=hex(pc),instruction=None,instruction_size=width,address=hex(pc),size=width,write=False,execute=True,value=None)
 if not u.reg_read(UC_ARM_REG_CPSR)&32 or pc&4095!=4094:return out
 m=describe_mapping(u,pc,False,2)
 if m.get('kind')!='valid_translation':return out
 physical=int(m['physical_address'],16)
 if not any(a<=physical and physical+2<=b for a,b in getattr(u,'_native_restartable_ram_ranges',())):return out
 if any(physical<b and a<physical+2 for a,b in getattr(u,'_checkpoint_mmio',{})):return out
 # Restrict to executable prefixes; execute-permission faults are not inferred
 # from data AP bits. Small-page XN and coarse PXN are checked explicitly.
 if m['level']==2 and (int(m['second_descriptor'],16)&1 or int(m['first_descriptor'],16)&4):return out
 if m['level']==1 and int(m['first_descriptor'],16)&0x10:return out
 sctlr=u.cpr_read(15,0,1,0,0,0,False)
 if sctlr&(1<<19) and m.get('ap') in (1,2,3):return out
 if sctlr&(1<<20) and m.get('ap')==3:return out
 raw=bytes(u.mem_read(physical,2));half=int.from_bytes(raw,'little')
 if half>>11 not in (0x1d,0x1e,0x1f):return out
 out.update(instruction=raw.hex(),instruction_size=4,size=4,cross_page_thumb32=True)
 return out
