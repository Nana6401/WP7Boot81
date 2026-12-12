from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--emulate-cycle-counter'", "parser.add_argument('--trace-hal-timers',action='store_true',help='Capture bounded donor HAL timer descriptors and callback results')\nparser.add_argument('--emulate-cycle-counter'",1).replace('kernel_chunk_progress=[]','kernel_chunk_progress=[]\nhal_timer_trace=[]',1)
needle='    if options.experiment_no_hw_debug:\n'
code='''    if options.trace_hal_timers:
        from armv7_mmu import debug_read
        def trace_timer(uc,address,size,label):
            if len(hal_timer_trace)>=16:return
            record=dict(site=label,pc=hex(address),r0=hex(uc.reg_read(UC_ARM_REG_R0)),r1=hex(uc.reg_read(UC_ARM_REG_R1)),r6=hex(uc.reg_read(UC_ARM_REG_R6)))
            pointer=uc.reg_read(UC_ARM_REG_R0) if label=='stall-entry' else uc.reg_read(UC_ARM_REG_R6)
            try:
                raw=debug_read(uc,pointer,256);record['descriptor']=dict(address=hex(pointer),hex=raw.hex())
                callback=struct.unpack_from('<I',raw,0x58)[0];context=struct.unpack_from('<I',raw,0x3c)[0]
                record.update(callback=hex(callback),context=hex(context))
                record['callback_code']=debug_read(uc,callback&~1,96).hex()
                if context:record['context_data']=debug_read(uc,context,128).hex()
            except (ValueError,UcError):pass
            hal_timer_trace.append(record)
        for rva,label in [(0x8c18,'stall-entry'),(0x8cd6,'counter-return')]:
            u.hook_add(UC_HOOK_CODE,trace_timer,label,begin=hal_base+rva,end=hal_base+rva)
'''
s=s.replace(needle,code+needle,1).replace("out['cycle_counter_model']=", "out['hal_timer_trace']=hal_timer_trace\nout['cycle_counter_model']=",1);p.write_text(s)
