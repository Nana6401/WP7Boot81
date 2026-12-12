from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--no-report'", "parser.add_argument('--report-name',help='Separate JSON report filename (no directory)')\nparser.add_argument('--trace-device',action='store_true',help='Trace physical and virtual winload initialization checkpoints')\nparser.add_argument('--no-report'")
s=s.replace("if not 1<=options.instruction_budget", "if options.report_name and (Path(options.report_name).name!=options.report_name or not options.report_name.endswith('.json')):parser.error('Invalid report name')\nif not 1<=options.instruction_budget")
s=s.replace("out['winload_checkpoints']=", "out['device_checkpoints']=device_checkpoints\nout['winload_checkpoints']=")
s=s.replace("if not options.no_report:(root/'outputs/bootloader/analysis'/name).write_text", "if options.report_name:name=options.report_name\nif not options.no_report:(root/'outputs/bootloader/analysis'/name).write_text")
needle='\n\ntry:\n    u.emu_start'
assert needle in s
s=s.replace(needle,'''
device_checkpoints=[]
def device_checkpoint(uc,address,size,info):
    image_base,rva=info
    device_checkpoints.append(dict(pc=hex(address),base=hex(image_base),rva=hex(rva),r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r2=hex(u.reg_read(UC_ARM_REG_R2)),r3=hex(u.reg_read(UC_ARM_REG_R3)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
if options.trace_device:
    # Original donor instruction boundaries, instrumented at both observed image bases.
    import pefile
    donor=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi'))
    decoder=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
    checkpoints=set()
    for first,length in [(0x28f4,0xe0),(0x2e6b0,0x2b0)]:
        for ins in decoder.disasm(donor.get_data(first,length),first):
            if ins.mnemonic in ('bl','blx'):checkpoints.add(ins.address+ins.size)
    for image_base in [0x681000,0x80000000]:
        for rva in checkpoints:
            point=image_base+rva
            u.hook_add(UC_HOOK_CODE,device_checkpoint,(image_base,rva),begin=point,end=point)

try:
    u.emu_start''')
p.write_text(s)
