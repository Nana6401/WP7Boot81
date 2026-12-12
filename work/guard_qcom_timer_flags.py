from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("if options.emulate_qcom_timers and not (options.donor_acpi and options.firmware_mmu):", "if options.emulate_qcom_timers and not (options.donor_acpi and options.firmware_mmu and options.emulate_yield_hint):");p.write_text(s)
