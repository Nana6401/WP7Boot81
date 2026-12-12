from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("            if protocol is not None and attributes in (1,2,4):\n                status=0\n                if attributes!=4:\n                    if not interface:status=0x80000002\n                    else:put(interface,protocol)", """            if attributes in (1,2,4):
                known_handle=any(h==device for h,g in protocol_registry)
                status=0 if protocol is not None else 0x80000003 if known_handle else 0x80000002
                if attributes!=4:
                    if not interface:status=0x80000002
                    elif status==0:put(interface,protocol)
                    elif status==0x80000003:put(interface,0)""")
p.write_text(s)
