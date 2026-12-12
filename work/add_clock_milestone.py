from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--deliver-timer-irqs'", "parser.add_argument('--stop-after-clock-init',action='store_true',help='Stop after original HAL clock initialization returns success; requires explicit timer IRQ delivery')\nparser.add_argument('--deliver-timer-irqs'",1)
s=s.replace("if options.deliver_timer_irqs and not", "if options.stop_after_clock_init and not options.deliver_timer_irqs:parser.error('Clock milestone requires timer IRQ delivery')\nif options.deliver_timer_irqs and not",1)
s=s.replace('timer_irq_events=[]','timer_irq_events=[]\nclock_initialization_events=[]',1)
needle='    if options.emulate_qcom_timers:\n        def timer_stall_entry'
code='''    if options.deliver_timer_irqs:
        def clock_init_entry(uc,address,size,label):
            if len(clock_initialization_events)>=16:return
            lr=uc.reg_read(UC_ARM_REG_LR)&~1;sp=uc.reg_read(UC_ARM_REG_SP)
            event=dict(function=label,caller=hex(lr),entry_sp=hex(sp),returned=False)
            clock_initialization_events.append(event)
            def clock_return(uc,address,size,event):
                global stop_reason_override
                if event['returned'] or uc.reg_read(UC_ARM_REG_SP)!=int(event['entry_sp'],16):return
                event.update(returned=True,result=hex(uc.reg_read(UC_ARM_REG_R0)),irq_entries=len(timer_irq_events),gic_acknowledgements=len(gic_model.acknowledgements),gic_eois=len(gic_model.eois))
                if options.stop_after_clock_init and event['function']=='HalpTimerInitializeClock' and uc.reg_read(UC_ARM_REG_R0)==0:
                    stop_reason_override='Native HAL clock initialization returned success (bounded milestone)';uc.emu_stop()
            u.hook_add(UC_HOOK_CODE,clock_return,event,begin=lr,end=lr)
        for rva,label in [(0x9968,'HalpTimerInitializeClock'),(0x86f8,'HalpTimerWaitForPhase0Interrupt')]:
            u.hook_add(UC_HOOK_CODE,clock_init_entry,label,begin=hal_base+rva,end=hal_base+rva)
'''
assert needle in s;s=s.replace(needle,code+needle,1).replace("out['timer_irq_delivery']=", "out['clock_initialization_events']=clock_initialization_events\nout['timer_irq_delivery']=",1)
p.write_text(s)
