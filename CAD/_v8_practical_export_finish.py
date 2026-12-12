import os,sys,shutil,runpy
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path(os.environ['REMOTE_OUTPUT_DIR']);P=R/'revision_practical_v8/candidate';shutil.copy2(P/'Ball_v8.FCStd',O/'Ball_v8.FCStd');shutil.copytree(P/'print_checks',O/'print_checks');sys.argv=['_v8_practical_post_export.py'];runpy.run_path(str(R/'_v8_practical_post_export.py'),run_name='__main__')
