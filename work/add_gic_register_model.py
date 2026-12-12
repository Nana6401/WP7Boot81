from pathlib import Path
p=Path('work/qcom_timer_model.py');s=p.read_text().replace('def reserve_timer_page(descriptors):','def reserve_timer_page(descriptors,start=QcomTimerBank.BASE):').replace(' start=QcomTimerBank.BASE;end=start+4096;result=[];covered=0',' end=start+4096;result=[];covered=0');p.write_text(s)
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("model['descriptors']=reserve_timer_page(model['descriptors'])", "for mmio_page in [0x02000000,0x02002000,0x0200a000]:model['descriptors']=reserve_timer_page(model['descriptors'],mmio_page)",1)
needle='qcom_timer_bank=None'
code='''gic_model=None
gic_accesses=[]
if options.emulate_qcom_timers:
    from gicv2_model import GicV2
    gic_model=GicV2()
    for mmio_page in [GicV2.DIST,GicV2.CPU]:u.mem_map(mmio_page,4096)
    def gic_access(uc,access,address,size,value,data):
        global stop_reason_override
        try:
            if access==UC_MEM_READ:
                result=gic_model.access(address,size)
                uc.mem_write(address,int(result).to_bytes(size,'little'))
            else:gic_model.access(address,size,True,value);result=value
            if len(gic_accesses)<128:gic_accesses.append(dict(operation='read' if access==UC_MEM_READ else 'write',physical=hex(address),value=hex(result)))
        except ValueError as error:
            stop_reason_override='Unsupported GIC register model operation: '+str(error)
            gic_accesses.append(dict(error=str(error),physical=hex(address)))
            uc.emu_stop()
    for mmio_page in [GicV2.DIST,GicV2.CPU]:u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,gic_access,begin=mmio_page,end=mmio_page+4095)
'''
s=s.replace(needle,code+needle,1)
old="        tables=bytearray(tables);timer=0x0200a000\n        coarse=struct.unpack_from('<I',tables,(timer>>20)*4)[0]&~0x3ff\n        struct.pack_into('<I',tables,coarse-table_base+((timer>>12)&255)*4,timer|0x437)"
new="        tables=bytearray(tables)\n        for timer in [0x02000000,0x02002000,0x0200a000]:\n            coarse=struct.unpack_from('<I',tables,(timer>>20)*4)[0]&~0x3ff\n            struct.pack_into('<I',tables,coarse-table_base+((timer>>12)&255)*4,timer|0x437)"
assert old in s;s=s.replace(old,new);s=s.replace("out['qcom_timer_model']=", "out['gic_register_model']=dict(enabled=gic_model is not None,scope='Register initialization only; no CPU IRQ injection',accesses=gic_accesses)\nout['qcom_timer_model']=",1);p.write_text(s)
