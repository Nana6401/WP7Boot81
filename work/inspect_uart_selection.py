exec(open('work/inspect_legacy_uart_init.py').read().split('for export')[0]);base=p.OPTIONAL_HEADER.ImageBase;cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for a,n in [(0x5c28,0x160),(0x7500,0x100)]:
 print('START',hex(a))
 for i in cs.disasm(p.get_data(a,n),a):print(hex(i.address),i.mnemonic,i.op_str)
