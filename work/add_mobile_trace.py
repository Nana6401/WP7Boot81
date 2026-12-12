from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('datetime,re','datetime,re,collections')
s=s.replace("parser.add_argument('--instruction-budget'","parser.add_argument('--trace-mobile',action='store_true',help='Keep bounded mobile-startup basic-block trace')\nparser.add_argument('--instruction-budget'")
s=s.replace("u.hook_add(UC_HOOK_MEM_INVALID,invalid)","""u.hook_add(UC_HOOK_MEM_INVALID,invalid)
mobile_trace=collections.deque(maxlen=256)
def trace_mobile(uc,address,size,data):
    mobile_trace.append(dict(pc=hex(address),size=size,r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sp=hex(u.reg_read(UC_ARM_REG_SP))))
if options.trace_mobile:u.hook_add(UC_HOOK_BLOCK,trace_mobile,begin=0x5f9000,end=0x6d3fff)
""")
s=s.replace("out['mapped_pe_images']=[]","out['mobile_trace']=list(mobile_trace)\nout['mapped_pe_images']=[]")
p.write_text(s)
