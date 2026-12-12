from pathlib import Path
import json
for src,dst in [('work/mmu-probe.log','outputs/bootloader/analysis/efi-mmu-probe.json'),('work/mmu-uc-probe.log','outputs/bootloader/analysis/efi-mmu-uc-probe.json')]:
 p=json.loads(Path(src).read_text());Path(dst).write_text(json.dumps(p,indent=2));print(dst,p['stop_reason'],p.get('winload_checkpoints'))
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--ram-uncached'","parser.add_argument('--no-report',action='store_true',help='Do not replace probe reports when initializing adapter tests')\nparser.add_argument('--ram-uncached'")
s=s.replace("    (root/'outputs/bootloader/analysis/console-output.txt').write_text", "    if not options.no_report:(root/'outputs/bootloader/analysis/console-output.txt').write_text")
s=s.replace("(root/'outputs/bootloader/analysis'/name).write_text", "if not options.no_report:(root/'outputs/bootloader/analysis'/name).write_text")
p.write_text(s)
for name in ['test_mmu_reservation.py','test_mmu_cache_capability.py','test_firmware_adapters.py']:
 p=Path('work')/name;s=p.read_text().replace("sys.argv=['probe',", "sys.argv=['probe','--no-report',");p.write_text(s)
