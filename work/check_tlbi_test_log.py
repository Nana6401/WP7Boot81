from pathlib import Path
print(Path('work/local-tlbi-translation-controls.log').read_text()[-500:])
