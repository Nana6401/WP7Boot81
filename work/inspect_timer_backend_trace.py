import json,struct,sys
sys.path.insert(0,'work/analysis-deps');from capstone import *
p=json.load(open('outputs/bootloader/analysis/efi-timer-backend-trace.json'));print('stop',p['stop_reason'],'HAL',p['hal_acpi_state']['image_base']);seen=set()
for t in p['hal_timer_trace']:
 print('site',t['site'],t['r0'],t['r1'],t.get('callback'),t.get('context'))
 if t.get('callback') in seen:continue
 seen.add(t.get('callback'));print(json.dumps(t,indent=2))
 if 'callback_code' in t:
  for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(bytes.fromhex(t['callback_code']),int(t['callback'],16)&~1):print(hex(i.address),i.mnemonic,i.op_str)
 if 'descriptor' in t:
  b=bytes.fromhex(t['descriptor']['hex']);print('freq',struct.unpack_from('<Q',b,0x80)[0],'bits',struct.unpack_from('<I',b,0x9c)[0])
