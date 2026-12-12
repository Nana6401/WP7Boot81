from pathlib import Path
p=Path('work/test_cp_access.py');s=p.read_text().replace('import sys,json','import sys,json\nfrom pathlib import Path').replace('for nsacr in [0,0xc00]:','results=[]\nfor nsacr in [0,0xc00]:').replace(" print(hex(nsacr),hex(u.reg_read(UC_ARM_REG_R1)),hex(u.cpr_read(15,0,1,1,2,0,False)))", " actual=u.reg_read(UC_ARM_REG_R1);assert actual==(0xf00000 if nsacr else 0)\n results.append(dict(nsacr=hex(nsacr),cpacr_after_guest_write=hex(actual)))\nPath('outputs/driver-port/firmware-vfp-access-tests.json').write_text(json.dumps(dict(scope='Isolated Cortex-A8 emulator coprocessor access permission controls; not physical measurements',passed=True,cases=results),indent=2))\nprint('Two firmware permission controls passed')")
p.write_text(s)
p=Path('work/test_nt_uart_driver.py');s=p.read_text();needle="u.mem_write(buf,struct.pack('<III',1,1,3));d=request(0xe,code=prepare,length=12)\ncheck('incomplete board preparation rejected',run(rd(d),device,irp)==0xc000000d)"
replace="""# Emulated clock/pin/ownership confirmations only; no physical backend is claimed.
for mock_confirmations in range(7):
 u.mem_write(buf,struct.pack('<III',1,1,mock_confirmations));d=request(0xe,code=prepare,length=12)
 check('mock clock/pin/ownership mask %d rejected'%mock_confirmations,run(rd(d),device,irp)==0xc000000d)
 check('incomplete mock preparation stays disarmed %d'%mock_confirmations,u.mem_read(ext+abi[19],1)==b'\\x00')"""
assert needle in s;s=s.replace(needle,replace);p.write_text(s)
