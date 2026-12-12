from pathlib import Path
p=Path('work/test_arm_uart_core.py');s=p.read_text()
s=s.replace('report=dict(passed=True', '''# Test the compiled C MMIO binding and ARM barriers, using a synthetic bank.
port=ops+0x300;bank=ops+0x400
for reg,value in [(UC_ARM_REG_R0,port),(UC_ARM_REG_R1,bank),(UC_ARM_REG_R2,256),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
u.emu_start(symbols['uartdm_bind_mapped'],0x10000,count=10000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==0
u.mem_write(bank+8,struct.pack('<I',12));u.mem_write(accepted,bytes(4))
for reg,value in [(UC_ARM_REG_R0,port+8),(UC_ARM_REG_R1,data),(UC_ARM_REG_R2,5),(UC_ARM_REG_R3,4),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
u.emu_start(symbols['uartdm_tx'],0x10000,count=100000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==0
assert struct.unpack('<I',u.mem_read(accepted,4))[0]==5
assert struct.unpack('<I',u.mem_read(bank+0x40,4))[0]==5
assert struct.unpack('<I',u.mem_read(bank+0x70,4))[0]==0x45
report=dict(native_C_MMIO_callbacks_and_ARM_barriers=True,passed=True''')
p.write_text(s)
