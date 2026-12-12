from pathlib import Path
p=Path('work/qcom_timer_model.py');s=p.read_text()+'''\ndef create_timer_banks(clock=time.perf_counter_ns):
 return {base:QcomTimerBank(clock) for base in [0x0200a000,0x0208a000,0x0209a000]}
''';p.write_text(s)
p=Path('work/probe_efi_entry.py');s=p.read_text();start=s.index('    from qcom_timer_model import QcomTimerBank\n',s.index('qcom_timer_banks={}'));end=s.index('    def qcom_timer_access',start)
s=s[:start]+'''    from qcom_timer_model import QcomTimerBank,create_timer_banks
    timer_clock=instruction_clock.now if instruction_clock else time.perf_counter_ns
    qcom_timer_banks=create_timer_banks(timer_clock)
    qcom_timer_bank=qcom_timer_banks[QcomTimerBank.BASE]
    for bank_base in qcom_timer_banks:u.mem_map(bank_base,4096)
'''+s[end:];p.write_text(s)
p=Path('work/test_instruction_clock.py');s=p.read_text().replace('from qcom_timer_model import QcomTimerBank','from qcom_timer_model import QcomTimerBank,create_timer_banks').replace("Path('outputs/verification", "all_clock=InstructionClock();banks=create_timer_banks(all_clock.now);all_clock.advance_instructions(1000000)\nassert len(banks)==3 and all(b.dgt.count()==6750 and b.gpt.count()==32 for b in banks.values())\nPath('outputs/verification",1).replace("'Batch-independent fractional accounting'", "'Batch-independent fractional accounting','All shared/per-CPU banks use the same clock'");p.write_text(s)
