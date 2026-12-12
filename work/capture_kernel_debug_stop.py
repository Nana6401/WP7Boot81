from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace('kernel_blocks=collections.deque(maxlen=64)','kernel_blocks=collections.deque(maxlen=64)\nkernel_debug_events=[]')
needle="if kernel_entry is not None and options.kernel_instructions:\n    def kernel_block"
s=s.replace(needle,"""if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    def kernel_debug_stop(uc,address,size,label):
        global stop_reason_override
        registers={f'r{i}':hex(u.reg_read(reg)) for i,reg in enumerate([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12])}
        registers.update(sp=hex(u.reg_read(UC_ARM_REG_SP)),lr=hex(u.reg_read(UC_ARM_REG_LR)),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)))
        record=dict(kind=label,pc=hex(address),rva=hex(address-int(kernel_entry['image_base'],16)),registers=registers,memory={})
        for name in ['r1','r2','r3','sp']:
            pointer=int(registers[name],16)
            try:
                data=debug_read(u,pointer,128)
                record['memory'][name]=dict(hex=data.hex(),ascii=''.join(chr(b) if 32<=b<127 else '.' for b in data))
            except (ValueError,UcError):pass
        kernel_debug_events.append(record)
        stop_reason_override='Kernel debug stop: '+label
        u.emu_stop()
    image_base=int(kernel_entry['image_base'],16)
    for exported in kernel_pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if exported.name==b'KeBugCheckEx':
            point=image_base+(exported.address&~1)
            u.hook_add(UC_HOOK_CODE,kernel_debug_stop,'KeBugCheckEx',begin=point,end=point)
    for rva in [0x21514,0x21518,0x2151c]:
        point=image_base+rva
        u.hook_add(UC_HOOK_CODE,kernel_debug_stop,'donor Thumb debugger trap',begin=point,end=point)
    def kernel_block""")
s=s.replace("out['kernel_instruction_budget']=", "out['kernel_debug_events']=kernel_debug_events\nout['kernel_instruction_budget']=")
p.write_text(s)
