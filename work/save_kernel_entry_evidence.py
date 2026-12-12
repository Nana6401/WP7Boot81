from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('root=Path(__file__).resolve().parents[1]',"root=next(parent for parent in Path(__file__).resolve().parents if (parent/'work/analysis-deps').is_dir() and (parent/'outputs').is_dir())")
needle="            stop_reason_override='NT kernel entry reached (stopped before first instruction)'"
s=s.replace(needle,"""            if not options.no_report:
                evidence=root/'outputs/bootloader/analysis/kernel-entry-evidence'
                evidence.mkdir(exist_ok=True)
                (evidence/'pe-header.bin').write_bytes(head)
                entry_code=debug_read(u,address,128)
                (evidence/'entry-code.bin').write_bytes(entry_code)
                (evidence/'loader-block-first256.bin').write_bytes(debug_read(u,u.reg_read(UC_ARM_REG_R0),256))
                kernel_entry['entry_first128_match_donor']=entry_code==kernel_pe.get_data(kernel_entry_rva&~1,128)
                kernel_entry['cpsr']=hex(u.reg_read(UC_ARM_REG_CPSR))
                kernel_entry['sp']=hex(u.reg_read(UC_ARM_REG_SP))
                kernel_entry['cp15']={name:hex(u.cpr_read(15,0,crn,0,opc2,0,False)) for name,crn,opc2 in [('sctlr',1,0),('ttbr0',2,0),('ttbr1',2,1),('ttbcr',2,2)]}
"""+needle)
p.write_text(s)
