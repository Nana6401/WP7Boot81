from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s=s.replace("parser.add_argument('--firmware-mmu'","parser.add_argument('--trace-winload',action='store_true',help='Trace fixed-base donor winload and stop at return')\nparser.add_argument('--firmware-mmu'")
needle="if options.trace_mobile:u.hook_add(UC_HOOK_BLOCK,trace_mobile,begin=0x5f9000,end=0x6d3fff)"
s=s.replace(needle,needle+'''
winload_trace=collections.deque(maxlen=256)
winload_entry_state=None
def winload_return(uc,address,size,data):
    global stop_reason_override
    stop_reason_override='Donor winload returned '+hex(u.reg_read(UC_ARM_REG_R0))
    u.emu_stop()
def winload_entry_hook(uc,address,size,data):
    global winload_entry_state
    winload_entry_state=dict(pc=hex(address),lr=hex(u.reg_read(UC_ARM_REG_LR)))
    target=u.reg_read(UC_ARM_REG_LR)&~1
    u.hook_add(UC_HOOK_CODE,winload_return,begin=target,end=target)
def trace_winload(uc,address,size,data):
    winload_trace.append(dict(pc=hex(address),size=size,r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r4=hex(u.reg_read(UC_ARM_REG_R4)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
if options.trace_winload:
    u.hook_add(UC_HOOK_CODE,winload_entry_hook,begin=0x6838f4,end=0x6838f4)
    u.hook_add(UC_HOOK_BLOCK,trace_winload,begin=0x681000,end=0x76ffff)
''')
s=s.replace("out['firmware_mmu']=", "out['winload_entry']=winload_entry_state\nout['winload_trace']=list(winload_trace)\nout['firmware_mmu']=")
p.write_text(s)
