from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent/'tools'))
from rebuild_integral import rebuild
rebuild(7)
