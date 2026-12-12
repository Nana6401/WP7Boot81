from pathlib import Path
p=Path('work/test_nt_uart_driver.py');s=p.read_text().replace('u.emu_start(addr|1,0,count=2000000)', '''try:u.emu_start(addr|1,0,count=2000000)
 except Exception:
  from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
  pc=u.reg_read(UC_ARM_REG_PC);print(hex(pc),[(i.mnemonic,i.op_str) for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(bytes(u.mem_read(pc,16)),pc)]);raise''');p.write_text(s)
