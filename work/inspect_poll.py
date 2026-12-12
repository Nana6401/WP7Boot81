exec(open('work/inspect_winload_alloc.py').read().split('for a,n')[0])
a=7087876-0x681000
print(hex(a))
for i in cs.disasm(p.get_data(a-16,100),a-16):print(hex(i.address),i.mnemonic,i.op_str)
