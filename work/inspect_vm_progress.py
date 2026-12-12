exec(open('work/inspect_winload_alloc.py').read().split('for a,n')[0])
for i in cs.disasm(p.get_data(0x800a0,70),0x800a0):print(hex(i.address),i.mnemonic,i.op_str)
