exec(open('work/inspect_legacy_uart_init.py').read().split('for export')[0])
base=p.OPTIONAL_HEADER.ImageBase
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for a,n in [(0x5b20,0x100),(0x55e0,0x100),(0x103b0,64)]:
 print('START',hex(a))
 for i in cs.disasm(p.get_data(a,n),base+a):print(hex(i.address-base),i.mnemonic,i.op_str)

