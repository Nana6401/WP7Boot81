from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('bypass three verified donor MMFR conditional branches','bypass five verified donor CPU-feature conditional branches').replace("0x2391aa:'c1f0a683'}","0x2391aa:'c1f0a683',0x2391cc:'c1f08c83',0x2391da:'c1f08583'}");p.write_text(s)
