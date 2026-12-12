from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();needle="out['debug_disabled_experiment']=debug_disabled_experiment"
code='''kernel_stop_state=None
if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    register_ids=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12]
    kernel_stop_state=dict(registers={f'r{i}':hex(u.reg_read(reg)) for i,reg in enumerate(register_ids)},memory={})
    kernel_stop_state['registers'].update(pc=hex(u.reg_read(UC_ARM_REG_PC)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sp=hex(u.reg_read(UC_ARM_REG_SP)),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)))
    for name,length in [('pc',64),('lr',32),('sp',256)]:
        pointer=int(kernel_stop_state['registers'][name],16)&~1
        try:kernel_stop_state['memory'][name]=dict(address=hex(pointer),hex=debug_read(u,pointer,length).hex())
        except (ValueError,UcError):pass
out['kernel_stop_state']=kernel_stop_state
'''
assert needle in s;s=s.replace(needle,code+needle,1);p.write_text(s)
