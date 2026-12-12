import os
from pathlib import Path
os.environ['CAD_CHECKPOINT_ONLY']='1'
p=Path(__file__).with_name('_v8_functional.py')
exec(compile(p.read_text(),str(p),'exec'),{'__name__':'__main__','__file__':str(p)})
