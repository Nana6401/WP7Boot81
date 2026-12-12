exec(open('work/inspect_winload_alloc.py').read().split('for a,n')[0])
for a,n in [(0x43124,350),(0x42300,380)]:
 print('START',hex(a))
 for i in cs.disasm(p.get_data(a,n),a):print(hex(i.address),i.mnemonic,i.op_str)
