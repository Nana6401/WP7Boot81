from pathlib import Path
for f in ['work/python/ffu-conversion.log','work/ffu-tools/ffu2img.py']:
 s=Path(f).read_text(errors='replace');print(f,s[:500] if 'log' in f else '\n'.join(x for x in s.splitlines() if '/' in x or 'print ' in x)[:1000])
