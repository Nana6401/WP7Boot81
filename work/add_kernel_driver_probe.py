from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--exit-boot-services'", "parser.add_argument('--kernel-instructions',type=int,default=0,help='Run a bounded offline kernel probe after validated entry')\nparser.add_argument('--exit-boot-services'")
s=s.replace("if options.exit_boot_services and not", "if not 0<=options.kernel_instructions<=1000000:parser.error('Kernel probe must be 0..1000000 instructions')\nif options.kernel_instructions and not options.exit_boot_services:parser.error('--kernel-instructions requires --exit-boot-services')\nif options.exit_boot_services and not")
s=s.replace("        if not firmware_exited or address&4095", "        if kernel_entry is not None or not firmware_exited or address&4095")
s=s.replace("evidence=root/'outputs/bootloader/analysis/kernel-entry-evidence'", "evidence=root/'outputs/bootloader/analysis'/('kernel-driver-entry-evidence' if options.kernel_instructions else 'kernel-entry-evidence')")
s=s.replace("if stop_reason_override:out['stop_reason']=stop_reason_override", """if stop_reason_override:out['stop_reason']=stop_reason_override
kernel_blocks=collections.deque(maxlen=64)
if kernel_entry is not None and options.kernel_instructions:
    def kernel_block(uc,address,size,data):kernel_blocks.append(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
    u.hook_add(UC_HOOK_BLOCK,kernel_block)
    stop_reason_override=None
    try:
        next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
        u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)
        out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed'
    except UcError as error:out['stop_reason']='Kernel probe: '+str(error)
out['kernel_instruction_budget']=options.kernel_instructions
out['kernel_blocks']=list(kernel_blocks)""")
s=s.replace("record['ttbr0_snapshot']='winload-fault-ttbr0.bin'", "record['ttbr0_snapshot']='winload-fault-ttbr0.bin'")
p.write_text(s)
