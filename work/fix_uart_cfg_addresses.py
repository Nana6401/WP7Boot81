from pathlib import Path
p=Path('work/trace_legacy_uart_cfg.py');s=p.read_text().replace('i.operands[-1].imm-base','(i.operands[-1].imm&0xffffffff)-base');p.write_text(s)
