"""Map all eight changed-cradle overhang interfaces to open cleanup routes."""
from pathlib import Path
R=Path(__file__).resolve().parent
source=(R/'_v8_integral_support.py').read_text()
source=source.replace("for name in('PendulumFrame','BatteryCase'):","for name in('BatteryCase',):")
source=source.replace("enumerate(row['floating_islands'])","enumerate(row['overhangs_beyond_45_degrees'])")
source=source.replace("'integral_support_access.json'","'integral_case_overhang_access.json'")
source=source.replace('sampled floating regions','sampled overhang interfaces')
source=source.replace("'part':name,'index':i","'part':name,'flag_type':'overhang_beyond_45_degrees','index':i")
exec(compile(source,str(R/'_v8_integral_support.py'),'exec'),{'__file__':str(R/'_v8_integral_support.py'),'__name__':'__main__'})
