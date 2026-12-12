from pathlib import Path
p=Path('work/test_arm_memory.py');s=p.read_text();s=s.replace('report=dict(passed=True', '''# Execute the software key queue as ARM machine code too.
queue=0x2026000;key=0x2026100;result=0x2026200
assert call('efi_input_reset',[queue])==0
u.mem_write(result,b'Z'*12)
assert call('efi_input_read_ex',[queue,result])==0x80000006
assert bytes(u.mem_read(result,12))==b'Z'*12
payload=struct.pack('<HHIB3x',0,65,0x80000001,0x80)
u.mem_write(key,payload)
assert call('efi_input_push',[queue,key])==0
assert call('efi_input_read_ex',[queue,result])==0
assert bytes(u.mem_read(result,12))==payload
report=dict(input_queue_ARM_execution=True,passed=True''');p.write_text(s)
