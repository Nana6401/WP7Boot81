from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--direct-ffu'", "parser.add_argument('--instruction-clock',action='store_true',help='Use declared instruction-progress virtual time with bounded advancement in known HAL delay loops; not physical timing')\nparser.add_argument('--direct-ffu'",1)
s=s.replace("if options.demand_ram_backing and not", "if options.instruction_clock and not (options.emulate_qcom_timers and options.emulate_cycle_counter):parser.error('Instruction clock requires both modeled timer sources')\nif options.demand_ram_backing and not",1)
needle='gic_model=None'
s=s.replace(needle,"instruction_clock=None\nif options.instruction_clock:\n    from instruction_clock import InstructionClock\n    instruction_clock=InstructionClock()\n"+needle,1)
s=s.replace('qcom_timer_bank=QcomTimerBank()', 'qcom_timer_bank=QcomTimerBank(instruction_clock.now) if instruction_clock else QcomTimerBank()',1)
s=s.replace('else QcomTimerBank()','else QcomTimerBank(instruction_clock.now) if instruction_clock else QcomTimerBank()',1)
s=s.replace('counter=EmulatedCycleCounter()', 'counter=EmulatedCycleCounter(clock=instruction_clock.now) if instruction_clock else EmulatedCycleCounter()',1)
s=s.replace("            yield_hint_emulation['count']+=1", "            if instruction_clock and rva in [0x7362,0x8cb8,0x8d1a]:instruction_clock.advance_wait()\n            yield_hint_emulation['count']+=1",1)
s=s.replace("        kernel_instruction_estimate+=kernel_tb_counts[key]", "        kernel_instruction_estimate+=kernel_tb_counts[key]\n        if instruction_clock:instruction_clock.advance_instructions(kernel_tb_counts[key])",1)
s=s.replace("out['demand_ram_backing']=", "out['instruction_clock']=dict(enabled=options.instruction_clock,scope='Declared 1 GHz instruction-rate control with 10 microsecond advances at known HAL delay hints; not measured hardware timing',nanoseconds=instruction_clock.ns if instruction_clock else 0,wait_advances=instruction_clock.wait_advances if instruction_clock else 0)\nout['demand_ram_backing']=",1)
p.write_text(s)
