from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("def trace_winload(uc,address,size,data):\n    winload_trace.append", """trace_checkpoint_time=0
def trace_winload(uc,address,size,data):
    global trace_checkpoint_time
    now=time.monotonic()
    if now-trace_checkpoint_time>=10:
        trace_checkpoint_time=now
        (root/'work/winload-live-checkpoint.json').write_text(json.dumps(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR)),recent_blocks=list(winload_trace)[-32:])))
    winload_trace.append""")
p.write_text(s)
