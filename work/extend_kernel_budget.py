from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--kernel-chunks'", "parser.add_argument('--max-timer-irqs',type=int,default=1024,help='Bound IRQ entries in extended runs (1..4096)')\nparser.add_argument('--kernel-time-limit',type=int,default=90,help='Kernel-stage wall-time safety limit in seconds (1..300)')\nparser.add_argument('--kernel-chunks'",1)
s=s.replace("if not 1<=options.kernel_chunks<=32:parser.error('Kernel chunks must be 1..32')", "if not 1<=options.kernel_chunks<=128:parser.error('Kernel chunks must be 1..128')\nif not 1<=options.max_timer_irqs<=4096:parser.error('IRQ bound must be 1..4096')\nif not 1<=options.kernel_time_limit<=300:parser.error('Kernel time bound must be 1..300')",1)
s=s.replace('irq_resume_count=0','irq_resume_count=0\nkernel_instruction_estimate=0\nkernel_tb_counts={}\nkernel_wall_started=None',1)
s=s.replace('global timer_irq_request,timer_irq_poll_blocks,stop_reason_override','global timer_irq_request,timer_irq_poll_blocks,stop_reason_override,kernel_instruction_estimate',1)
old='''        if not options.deliver_timer_irqs or stop_reason_override:return
        timer_irq_poll_blocks+=1
        if timer_irq_poll_blocks%32:return
        bank=qcom_timer_banks[0x0208a000]
        gic_model.set_line(17,bank.dgt.poll_irq());gic_model.set_line(18,bank.gpt.poll_irq())
        irq=gic_model.next_irq()
        if irq!=1023 and not uc.reg_read(UC_ARM_REG_CPSR)&0x80:
            if len(timer_irq_events)>=128:
                stop_reason_override='Bounded timer IRQ delivery limit reached';uc.emu_stop();return
            timer_irq_request=irq;uc.emu_stop()'''
new='''        if stop_reason_override:return
        timer_irq_poll_blocks+=1
        if timer_irq_poll_blocks%32==0:
            if time.perf_counter()-kernel_wall_started>options.kernel_time_limit:
                stop_reason_override='Kernel-stage wall-time safety limit reached';uc.emu_stop();return
            if options.deliver_timer_irqs:
                bank=qcom_timer_banks[0x0208a000]
                gic_model.set_line(17,bank.dgt.poll_irq());gic_model.set_line(18,bank.gpt.poll_irq())
                irq=gic_model.next_irq()
                if irq!=1023 and not uc.reg_read(UC_ARM_REG_CPSR)&0x80:
                    if len(timer_irq_events)>=options.max_timer_irqs:
                        stop_reason_override='Bounded timer IRQ delivery limit reached';uc.emu_stop();return
                    timer_irq_request=irq;uc.emu_stop();return
        key=(address,size,bool(uc.reg_read(UC_ARM_REG_CPSR)&32))
        if key not in kernel_tb_counts:
            tb=uc.ctl_request_cache(address)
            kernel_tb_counts[key]=tb[1] if tb[0]==address and tb[2]==size else max(1,(size+1)//2 if key[2] else (size+3)//4)
        kernel_instruction_estimate+=kernel_tb_counts[key]'''
assert old in s;s=s.replace(old,new,1)
s=s.replace('    for kernel_chunk in range(options.kernel_chunks):','    kernel_wall_started=time.perf_counter()\n    for kernel_chunk in range(options.kernel_chunks):\n        chunk_start_estimate=kernel_instruction_estimate',1)
s=s.replace("                next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)\n                u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)", "                remaining=options.kernel_instructions-(kernel_instruction_estimate-chunk_start_estimate)\n                if remaining<=0:break\n                next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)\n                u.emu_start(next_pc,ram+0x70000,count=remaining)",1)
s=s.replace("progress=dict(chunk=kernel_chunk+1,pc=", "progress=dict(chunk=kernel_chunk+1,estimated_kernel_instructions=kernel_instruction_estimate,irq_entries=len(timer_irq_events),pc=",1)
s=s.replace("instruction_accounting='Each IRQ continuation has its own instruction bound; chunk count is not an exact total retired-instruction count'", "instruction_accounting='Shared block-based estimate across IRQ continuations; final partial blocks may overcount, not an exact retired-instruction total'",1)
s=s.replace("out['kernel_max_chunks']=options.kernel_chunks", "out['kernel_instruction_estimate']=kernel_instruction_estimate\nout['kernel_wall_seconds']=time.perf_counter()-kernel_wall_started if kernel_wall_started else 0\nout['kernel_max_chunks']=options.kernel_chunks",1)
p.write_text(s)
