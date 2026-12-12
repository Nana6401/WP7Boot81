from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--emulate-qcom-timers'", "parser.add_argument('--deliver-timer-irqs',action='store_true',help='Route modeled CPU0 GPT/DGT matches through GIC acknowledgement and ARM IRQ vectors; bounded single-CPU experiment')\nparser.add_argument('--emulate-qcom-timers'",1)
s=s.replace("if options.emulate_qcom_timers and not", "if options.deliver_timer_irqs and not options.emulate_qcom_timers:parser.error('Timer IRQ delivery requires the explicit donor timer model')\nif options.emulate_qcom_timers and not",1)
# Keep timer line state synchronized with source acknowledgements/reprogramming.
s=s.replace("else:bank.write32(offset,value);result=value", "else:\n                bank.write32(offset,value);result=value\n                if options.deliver_timer_irqs and address&~4095==0x0208a000:\n                    gic_model.set_line(17,bank.dgt.irq_pending and bool(bank.dgt.enable&1))\n                    gic_model.set_line(18,bank.gpt.irq_pending and bool(bank.gpt.enable&1))",1)
s=s.replace('timer_stall_events=[]','timer_stall_events=[]\ntimer_irq_events=[]\ntimer_irq_request=None\ntimer_irq_poll_blocks=0\nirq_resume_count=0',1)
old="    def kernel_block(uc,address,size,data):kernel_blocks.append(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR))))"
new='''    def kernel_block(uc,address,size,data):
        global timer_irq_request,timer_irq_poll_blocks,stop_reason_override
        kernel_blocks.append(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
        if not options.deliver_timer_irqs or stop_reason_override:return
        timer_irq_poll_blocks+=1
        if timer_irq_poll_blocks%32:return
        bank=qcom_timer_banks[0x0208a000]
        gic_model.set_line(17,bank.dgt.poll_irq());gic_model.set_line(18,bank.gpt.poll_irq())
        irq=gic_model.next_irq()
        if irq!=1023 and not uc.reg_read(UC_ARM_REG_CPSR)&0x80:
            if len(timer_irq_events)>=128:
                stop_reason_override='Bounded timer IRQ delivery limit reached';uc.emu_stop();return
            timer_irq_request=irq;uc.emu_stop()
'''
assert old in s;s=s.replace(old,new,1)
old='''            next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
            u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)
            out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed' '''.rstrip()
new='''            while True:
                next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
                u.emu_start(next_pc,ram+0x70000,count=options.kernel_instructions)
                if timer_irq_request is None:break
                from arm_irq_entry import enter_irq
                irq=timer_irq_request;timer_irq_request=None
                event=enter_irq(u)
                if event is None:raise RuntimeError('IRQ became masked at a paused block boundary')
                event['irq']=irq;timer_irq_events.append(event);irq_resume_count+=1
            out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed' '''.rstrip()
assert old in s;s=s.replace(old,new,1)
s=s.replace("out['gic_register_model']=", "out['timer_irq_delivery']=dict(enabled=options.deliver_timer_irqs,events=timer_irq_events,extra_bounded_resumes=irq_resume_count,instruction_accounting='Each IRQ continuation has its own instruction bound; chunk count is not an exact total retired-instruction count')\nout['gic_register_model']=",1)
s=s.replace("accesses=gic_accesses)", "accesses=gic_accesses,acknowledgements=gic_model.acknowledgements if gic_model else [],eois=gic_model.eois if gic_model else [],cpu=gic_model.cpu if gic_model else {},enabled_words=gic_model.enabled[:9] if gic_model else [],pending_words=gic_model.pending[:9] if gic_model else [])",1)
p.write_text(s)
