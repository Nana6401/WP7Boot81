from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("    record['instruction_bytes']=bytes(u.mem_read(u.reg_read(UC_ARM_REG_PC),4)).hex()", """    try:
        if mmu_setup is not None:
            from armv7_mmu import debug_read
            record['instruction_bytes']=debug_read(u,u.reg_read(UC_ARM_REG_PC),4).hex()
        else:record['instruction_bytes']=bytes(u.mem_read(u.reg_read(UC_ARM_REG_PC),4)).hex()
    except (UcError,ValueError):record['instruction_bytes']=None""")
s=s.replace("        (root/'work/probe-chunk-progress.json').write_text", "        if chunk+1<options.instruction_chunks and not options.no_report:(root/'work/probe-chunk-progress.json').write_text")
p.write_text(s)
p=Path('work/test_arm_mmu.py');s=p.read_text().replace('build_identity,install_cpu,NORMAL_WBWA','build_identity,install_cpu,NORMAL_WBWA,debug_translate,debug_read')
s=s.replace("assert u.reg_read(UC_ARM_REG_R0)==0x12345678", "assert u.reg_read(UC_ARM_REG_R0)==0x12345678\nassert debug_translate(u,0x40000000)==0x200000\nassert debug_read(u,0x40000000,4)==struct.pack('<I',0x12345678)")
p.write_text(s)
