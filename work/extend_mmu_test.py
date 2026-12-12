from pathlib import Path
p=Path('work/test_arm_mmu.py');s=p.read_text();s=s.replace("report=dict(passed=True", """# Reconfigure an alias as uncached (strongly ordered); CPU must accept it.
u2=Uc(UC_ARCH_ARM,UC_MODE_ARM);u2.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
uncached=bytearray(fixture)
struct.pack_into('<I',uncached,(l1&0xfffffc00)-base,0x200000|0x432)
u2.mem_map(base,len(uncached));u2.mem_write(base,bytes(uncached))
u2.mem_map(0x10000,4096);u2.mem_write(0x10000,bytes.fromhex('000091e50000a0e1'))
u2.mem_map(0x200000,4096);u2.mem_write(0x200000,struct.pack('<I',0x87654321))
install_cpu(u2,base);u2.reg_write(UC_ARM_REG_R1,0x40000000)
u2.emu_start(0x10000,0x10004,count=1)
assert u2.reg_read(UC_ARM_REG_R0)==0x87654321
report=dict(uncached_page_CPU_access=True,passed=True""")
p.write_text(s)
