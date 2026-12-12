from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--trace-hal-timers'", "parser.add_argument('--emulate-qcom-timers',action='store_true',help='Reserve donor Qualcomm timer MMIO and model GPT/DGT counting; no IRQ delivery or Lumia 800 compatibility claim')\nparser.add_argument('--trace-hal-timers'",1)
s=s.replace("if options.emulate_cycle_counter and not", "if options.emulate_qcom_timers and not (options.donor_acpi and options.firmware_mmu):parser.error('Qualcomm timer model requires donor ACPI and firmware MMU')\nif options.emulate_cycle_counter and not",1)
needle="    entries=(Descriptor*len(model['descriptors']))"
s=s.replace(needle,"    if options.emulate_qcom_timers:\n        from qcom_timer_model import reserve_timer_page\n        model['descriptors']=reserve_timer_page(model['descriptors'])\n"+needle,1)
needle='mmu_setup=None'
code='''qcom_timer_bank=None
qcom_timer_accesses=[]
if options.emulate_qcom_timers:
    from qcom_timer_model import QcomTimerBank
    qcom_timer_bank=QcomTimerBank()
    u.mem_map(QcomTimerBank.BASE,4096)
    def qcom_timer_access(uc,access,address,size,value,data):
        global stop_reason_override
        offset=address-QcomTimerBank.BASE
        try:
            if size!=4 or offset&3:raise ValueError('Only aligned u32 timer accesses are modeled')
            if access==UC_MEM_READ:
                result=qcom_timer_bank.read32(offset)
                uc.mem_write(address,struct.pack('<I',result))
            else:qcom_timer_bank.write32(offset,value);result=value
            if len(qcom_timer_accesses)<64:qcom_timer_accesses.append(dict(pc=hex(uc.reg_read(UC_ARM_REG_PC)),operation='read' if access==UC_MEM_READ else 'write',offset=hex(offset),value=hex(result)))
        except ValueError as error:
            stop_reason_override='Unsupported Qualcomm timer MMIO: '+str(error)
            qcom_timer_accesses.append(dict(error=str(error),pc=hex(uc.reg_read(UC_ARM_REG_PC)),offset=hex(offset)))
            uc.emu_stop()
    u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,qcom_timer_access,begin=QcomTimerBank.BASE,end=QcomTimerBank.BASE+4095)
'''
s=s.replace(needle,code+needle,1)
needle="    tables,mmu_setup=build_identity(ranges,table_base)"
s=s.replace(needle,needle+'''
    if options.emulate_qcom_timers:
        tables=bytearray(tables);timer=0x0200a000
        coarse=struct.unpack_from('<I',tables,(timer>>20)*4)[0]&~0x3ff
        struct.pack_into('<I',tables,coarse-table_base+((timer>>12)&255)*4,timer|0x437)
        tables=bytes(tables);mmu_setup['device_page_control']=dict(physical=hex(timer),pte='0x437',scope='Shareable Device/XN donor timer MMIO in emulator only')
''',1)
s=s.replace('hal_timer_trace=[]','hal_timer_trace=[]\ntimer_stall_events=[]',1)
needle='    if options.trace_hal_timers:\n'
code='''    if options.emulate_qcom_timers:
        def timer_stall_entry(uc,address,size,data):
            if len(timer_stall_events)>=16:return
            lr=uc.reg_read(UC_ARM_REG_LR)&~1;sp=uc.reg_read(UC_ARM_REG_SP)
            event=dict(timer=hex(uc.reg_read(UC_ARM_REG_R0)),caller=hex(lr),entry_sp=hex(sp),requested_microseconds=uc.reg_read(UC_ARM_REG_R2)|(uc.reg_read(UC_ARM_REG_R3)<<32),returned=False)
            timer_stall_events.append(event)
            def timer_stall_return(uc,pc,size,event):
                if not event['returned'] and uc.reg_read(UC_ARM_REG_SP)==int(event['entry_sp'],16):event['returned']=True
            u.hook_add(UC_HOOK_CODE,timer_stall_return,event,begin=lr,end=lr)
        u.hook_add(UC_HOOK_CODE,timer_stall_entry,begin=hal_base+0x8c18,end=hal_base+0x8c18)
'''
s=s.replace(needle,code+needle,1)
s=s.replace("out['hal_timer_trace']=", "out['qcom_timer_model']=dict(enabled=options.emulate_qcom_timers,scope='Donor MMIO counting control; no hardware timer interrupts delivered or phone compatibility established',accesses=qcom_timer_accesses,reads=qcom_timer_bank.reads if qcom_timer_bank else 0,writes=qcom_timer_bank.writes if qcom_timer_bank else [],stall_events=timer_stall_events)\nout['hal_timer_trace']=",1);p.write_text(s)
