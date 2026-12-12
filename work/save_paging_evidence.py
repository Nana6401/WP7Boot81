from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("    faults.append(record)","""    record['instruction_bytes']=bytes(u.mem_read(u.reg_read(UC_ARM_REG_PC),4)).hex()
    table=int(record['cp15']['ttbr0'],16)&~0x3fff
    if table:
        try:
            (root/'outputs/bootloader/analysis/winload-fault-ttbr0.bin').write_bytes(bytes(u.mem_read(table,0x4000)))
            record['ttbr0_snapshot']='winload-fault-ttbr0.bin'
        except UcError:pass
    faults.append(record)""")
p.write_text(s)
