from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--kernel-instructions'", "parser.add_argument('--kernel-chunks',type=int,default=1,help='Continue bounded kernel execution chunks in the same CPU state, stopping on the first error')\nparser.add_argument('--kernel-instructions'",1)
s=s.replace("if not 0<=options.kernel_instructions", "if not 1<=options.kernel_chunks<=32:parser.error('Kernel chunks must be 1..32')\nif options.kernel_chunks>1 and not options.kernel_instructions:parser.error('Kernel chunks require a kernel instruction budget')\nif not 0<=options.kernel_instructions",1)
s=s.replace('debug_disabled_experiment=[]','debug_disabled_experiment=[]\nkernel_chunk_progress=[]',1)
old='''    try:
        next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
        u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)
        out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed'
    except UcError as error:out['stop_reason']='Kernel probe: '+str(error)'''
new='''    for kernel_chunk in range(options.kernel_chunks):
        try:
            next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
            u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)
            out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed'
        except UcError as error:out['stop_reason']='Kernel probe: '+str(error)
        progress=dict(chunk=kernel_chunk+1,pc=hex(u.reg_read(UC_ARM_REG_PC)),stop=out['stop_reason'])
        kernel_chunk_progress.append(progress)
        print('KERNEL_PROGRESS '+json.dumps(progress),flush=True)
        if out['stop_reason']!='Bounded kernel instruction probe completed':break'''
assert old in s;s=s.replace(old,new);s=s.replace("out['kernel_instruction_budget']=options.kernel_instructions", "out['kernel_chunk_progress']=kernel_chunk_progress\nout['kernel_max_chunks']=options.kernel_chunks\nout['kernel_instruction_budget']=options.kernel_instructions",1);p.write_text(s)
