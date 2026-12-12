from pathlib import Path
p=Path('outputs/bootloader/analysis/KERNEL-ENTRY-MILESTONE.md');s=p.read_text().replace('The existing compiled C memory helper validates the image handle / current map key and ends memory services.','The adapter checks the image handle and uses the existing compiled C memory helper to validate the current map key and end memory services.');p.write_text(s)
