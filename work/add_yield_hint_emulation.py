from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--donor-acpi'", "parser.add_argument('--emulate-yield-hint',action='store_true',help='Handle one verified donor HAL YIELD as a no-op in the single-vCPU emulator')\nparser.add_argument('--donor-acpi'",1)
s=s.replace("if options.donor_acpi and not", "if options.emulate_yield_hint and (not options.kernel_instructions or not options.report_name):parser.error('YIELD emulation requires a separately reported bounded kernel run')\nif options.donor_acpi and not",1)
s=s.replace('kernel_chunk_progress=[]','kernel_chunk_progress=[]\nyield_hint_emulation=dict(enabled=options.emulate_yield_hint,count=0,scope="One verified HAL hint site, single emulated CPU only")',1)
needle='    if options.experiment_no_hw_debug:\n'
code='''    if options.emulate_yield_hint:
        hal_init_import=next(i for d in kernel_pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'hal.dll' for i in d.imports if i.name==b'HalInitSystem')
        iat=image_base+hal_init_import.address-kernel_pe.OPTIONAL_HEADER.ImageBase
        hal_base=(struct.unpack('<I',debug_read(u,iat,4))[0]&~1)-0x2b038
        hint=hal_base+0x7362
        assert debug_read(u,hint,2)==bytes.fromhex('10bf'),'HAL YIELD site mismatch'
        yield_hint_emulation['address']=hex(hint)
        def yield_hint(uc,address,size,data):
            yield_hint_emulation['count']+=1
            uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
        u.hook_add(UC_HOOK_CODE,yield_hint,begin=hint,end=hint)
'''
s=s.replace(needle,code+needle,1);s=s.replace("out['kernel_chunk_progress']=", "out['yield_hint_emulation']=yield_hint_emulation\nout['kernel_chunk_progress']=",1);p.write_text(s)
