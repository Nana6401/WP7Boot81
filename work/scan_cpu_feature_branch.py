exec(open('work/find_cpu_feature_branch.py').read().split('items=')[0])
for address in range(0x238e00,0x23a8fa,2):
 for ins in cs.disasm(p.get_data(address,4),address,count=1):
  if ins.mnemonic.startswith('b') and '0x23a8fa' in ins.op_str:
   print('BRANCH',hex(address))
   for i in cs.disasm(p.get_data(address-40,48),address-40):print(hex(i.address),i.mnemonic,i.op_str)
