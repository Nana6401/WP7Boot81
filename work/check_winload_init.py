from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('winload_entry_state=None','winload_entry_state=None\nwinload_checkpoints=[]')
s=s.replace("if options.trace_winload:\n    u.hook_add", """def winload_checkpoint(uc,address,size,data):
    winload_checkpoints.append(dict(rva=hex(address-0x681000),r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r2=hex(u.reg_read(UC_ARM_REG_R2)),r3=hex(u.reg_read(UC_ARM_REG_R3)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sctlr=hex(u.cpr_read(15,0,1,0,0,0,False)),ttbr0=hex(u.cpr_read(15,0,2,0,0,0,False))))
if options.trace_winload:
    for rva in [0x10092,0x10094,0x43180,0x4318e,0x43198,0x431ce,0x2e792,0x2e7a6]:
        point=0x681000+rva
        u.hook_add(UC_HOOK_CODE,winload_checkpoint,begin=point,end=point)
    u.hook_add""")
s=s.replace("out['winload_entry']=", "out['winload_checkpoints']=winload_checkpoints\nout['winload_entry']=")
p.write_text(s)
