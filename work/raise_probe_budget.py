from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('<=200000000','<=1000000000').replace('1..200000000','1..1000000000');p.write_text(s)
