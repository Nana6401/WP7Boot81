exec(open('work/inspect_winload_alloc.py').read().split('for a,n')[0])
for a,n in [(0x424d4,400)]:
 for i in cs.disasm(p.get_data(a,n),a):print(hex(i.address),i.mnemonic,i.op_str)
