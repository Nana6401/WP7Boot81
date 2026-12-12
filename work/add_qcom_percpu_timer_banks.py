from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('[0x02000000,0x02002000,0x0200a000]','[0x02000000,0x02002000,0x0200a000,0x0208a000,0x0209a000]')
s=s.replace('qcom_timer_bank=None','qcom_timer_bank=None\nqcom_timer_banks={}',1)
s=s.replace('    u.mem_map(QcomTimerBank.BASE,4096)','    for bank_base in [0x0200a000,0x0208a000,0x0209a000]:\n        qcom_timer_banks[bank_base]=qcom_timer_bank if bank_base==QcomTimerBank.BASE else QcomTimerBank()\n        u.mem_map(bank_base,4096)',1)
s=s.replace('        offset=address-QcomTimerBank.BASE','        bank=qcom_timer_banks[address&~4095]\n        offset=address&4095',1).replace('result=qcom_timer_bank.read32(offset)','result=bank.read32(offset)',1).replace('else:qcom_timer_bank.write32(offset,value);result=value','else:bank.write32(offset,value);result=value',1)
s=s.replace("offset=hex(offset),value=hex(result)))", "physical=hex(address),offset=hex(offset),value=hex(result)))",1)
s=s.replace('    u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,qcom_timer_access,begin=QcomTimerBank.BASE,end=QcomTimerBank.BASE+4095)', '    for bank_base in qcom_timer_banks:u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,qcom_timer_access,begin=bank_base,end=bank_base+4095)',1)
s=s.replace("reads=qcom_timer_bank.reads if qcom_timer_bank else 0,writes=qcom_timer_bank.writes if qcom_timer_bank else [],stall_events=timer_stall_events)", "reads=sum(b.reads for b in qcom_timer_banks.values()),writes=qcom_timer_bank.writes if qcom_timer_bank else [],banks={hex(base):dict(reads=b.reads,writes=b.writes,gpt_enable=b.gpt.enable,dgt_enable=b.dgt.enable) for base,b in qcom_timer_banks.items()},stall_events=timer_stall_events)",1)
p.write_text(s)
