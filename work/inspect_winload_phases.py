exec(open('work/inspect_winload_alloc.py').read().split('for a,n')[0])
for i in cs.disasm(p.get_data(0x29e8,1300),0x29e8):print(hex(i.address),i.mnemonic,i.op_str)
