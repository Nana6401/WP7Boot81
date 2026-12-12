from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--instruction-budget'", "parser.add_argument('--instruction-chunks',type=int,default=1,help='Continue up to N bounded instruction chunks without resetting guest state')\nparser.add_argument('--instruction-budget'")
s=s.replace("if not 1<=options.instruction_budget", "if not 1<=options.instruction_chunks<=8:parser.error('Instruction chunks must be 1..8')\nif not 1<=options.instruction_budget")
old="""try:
    u.emu_start(entry,ram+0x70000,count=options.instruction_budget)
    out['stop_reason']='guest requested system reset (not executed)' if requests and requests[-1]['service']=='RuntimeServices.ResetSystem' else 'unimplemented firmware service request' if requests and 'implemented' not in requests[-1] else 'EFI entry returned' if u.reg_read(UC_ARM_REG_PC)==ram+0x70000 else 'instruction budget exhausted'
except UcError as error:out['stop_reason']=str(error)"""
new="""completed_chunks=0
try:
    next_entry=entry
    for chunk in range(options.instruction_chunks):
        u.emu_start(next_entry,ram+0x70000,count=options.instruction_budget)
        completed_chunks=chunk+1
        out['stop_reason']='guest requested system reset (not executed)' if requests and requests[-1]['service']=='RuntimeServices.ResetSystem' else 'unimplemented firmware service request' if requests and 'implemented' not in requests[-1] else 'EFI entry returned' if u.reg_read(UC_ARM_REG_PC)==ram+0x70000 else 'instruction budget exhausted'
        if stop_reason_override or out['stop_reason']!='instruction budget exhausted':break
        next_entry=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
        (root/'work/probe-chunk-progress.json').write_text(json.dumps(dict(completed_chunks=completed_chunks,pc=hex(next_entry),requests=len(requests))))
except UcError as error:out['stop_reason']=str(error)
out['completed_instruction_chunks']=completed_chunks
out['max_instruction_chunks']=options.instruction_chunks"""
assert old in s;s=s.replace(old,new);p.write_text(s)
