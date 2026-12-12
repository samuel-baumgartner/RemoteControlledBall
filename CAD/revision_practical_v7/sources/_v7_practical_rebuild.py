from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from rebuild_practical import rebuild
rebuild(7)
