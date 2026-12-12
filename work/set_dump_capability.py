from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('input_library=None',"""if options.emulated_nvram:
    # Explicit model default: this emulator provides no offline crash-dump facility.
    nvram.setdefault('77fa9abd-0359-4d32-bd60-28f4e78f784b:OfflineMemoryDumpUseCapability',dict(attributes=7,data='00'))
input_library=None""")
p.write_text(s)
