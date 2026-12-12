from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s=s.replace("parser.add_argument('--trace-winload'","parser.add_argument('--ram-uncached',action='store_true',help='Advertise UC and WB capabilities for modeled usable RAM')\nparser.add_argument('--trace-winload'")
s=s.replace("    entries=(Descriptor*len(model['descriptors']))", "    if options.ram_uncached:\n        for d in model['descriptors']:\n            if 1<=d['type']<=7:d['attributes']|=1\n    entries=(Descriptor*len(model['descriptors']))")
s=s.replace("out['firmware_mmu']=", "out['ram_uncached_capability']=options.ram_uncached\nout['firmware_mmu']=")
s=s.replace("name='efi-mmu-probe.json'", "name='efi-mmu-uc-probe.json' if options.ram_uncached else 'efi-mmu-probe.json'")
p.write_text(s)
