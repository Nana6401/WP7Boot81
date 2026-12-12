from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace('trace_checkpoint_time=0','trace_checkpoint_time=0\nlast_winload_block=None\nrepeated_winload_blocks=0')
s=s.replace('    global trace_checkpoint_time\n    now=time.monotonic()', '''    global trace_checkpoint_time,last_winload_block,repeated_winload_blocks
    if address==last_winload_block:
        repeated_winload_blocks+=1
        if repeated_winload_blocks%65536:return
    else:
        last_winload_block=address;repeated_winload_blocks=0
    now=time.monotonic()''')
p.write_text(s)
