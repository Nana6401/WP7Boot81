from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();old="    faults.append(dict(access=access,address=hex(address),size=size,pc=hex(u.reg_read(UC_ARM_REG_PC))))"
new="""    record=dict(access=access,address=hex(address),size=size,pc=hex(u.reg_read(UC_ARM_REG_PC)))
    record['registers']={name:hex(u.reg_read(reg)) for name,reg in [('r0',UC_ARM_REG_R0),('r1',UC_ARM_REG_R1),('r2',UC_ARM_REG_R2),('r3',UC_ARM_REG_R3),('r4',UC_ARM_REG_R4),('lr',UC_ARM_REG_LR),('sp',UC_ARM_REG_SP),('cpsr',UC_ARM_REG_CPSR)]}
    record['cp15']={name:hex(u.cpr_read(15,0,crn,0,opc2,0,False)) for name,crn,opc2 in [('sctlr',1,0),('ttbr0',2,0),('ttbr1',2,1),('ttbcr',2,2)]}
    faults.append(record)"""
assert old in s;s=s.replace(old,new);p.write_text(s)
