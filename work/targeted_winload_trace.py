from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s=s.replace("parser.add_argument('--trace-winload'","parser.add_argument('--trace-blocks',action='store_true',help='Enable costly bounded winload block tracing')\nparser.add_argument('--trace-winload'")
s=s.replace("    u.hook_add(UC_HOOK_BLOCK,trace_winload,begin=0x681000,end=0x76ffff)", "    if options.trace_blocks:u.hook_add(UC_HOOK_BLOCK,trace_winload,begin=0x681000,end=0x76ffff)")
p.write_text(s)
