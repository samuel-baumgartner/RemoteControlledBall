"""Estimated hardware envelope, no firmware caps or artificial pitch/torque reserve.
Quasi-steady straight rolling with ideal control; not measured pull-out performance.
Motor curve follows sim/ballsim.js. Pitch optimized over 0..180 degrees; steering neutral.
"""
import json,math,pathlib,zipfile,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]

def motor_torque(w, voltage=11.1):
    ke=.43/(math.sqrt(2)*1.7)
    resistance=2.25
    reactance=50*w*.0028
    emf=ke*w
    a=resistance**2+reactance**2
    disc=(resistance*emf)**2-a*(emf**2-voltage**2)
    current=max(0,(-resistance*emf+math.sqrt(max(0,disc)))/a)
    return .43*min(current,.7071*1.5)/1.7

rows=[]
for d in json.load(open(ROOT/'mass_audit.json')):
    xml=ET.fromstring(zipfile.ZipFile(ROOT/d['file']).read('Document.xml'))
    p={x.attrib['name']:x[0].attrib.get('value') for x in xml.find(".//ObjectData/Object[@name='Params']/Properties")}
    R=float(p['outer_ball_radius'])/1000
    G=float(p.get('ring_teeth',p.get('big_gear_teeth')))/float(p['pinion_teeth'])
    shell=.382;M=sum(d['mass'].values())+shell;S=d['S']/1000
    meff=M+2*shell/3+54e-7*G**2/R**2
    def resistance(v):
        return .25*R+2e-4*v/R+.5*1.2*.47*math.pi*R**2*v*v*R
    def drive_available(v, voltage):
        return min(9.81*S,.8*G*motor_torque(G*v/R,voltage))
    def ceiling(voltage):
        if drive_available(0,voltage)<=resistance(0):return 0.0
        lo,hi=0.,10.
        for _ in range(80):
            v=(lo+hi)/2
            if drive_available(v,voltage)>resistance(v):lo=v
            else:hi=v
        return (lo+hi)/2
    v=ceiling(11.1)
    # Max acceleration at zero speed: optimize steady pitch, then motor and traction bounds.
    candidates=[]
    for i in range(18001):
        th=math.radians(i/100)
        a=(9.81*S*math.sin(th)-resistance(0))/(meff*R+S*math.cos(th))
        candidates.append((a,i/100))
    apitch,theta=max(candidates)
    amotor=(.8*G*motor_torque(0)-resistance(0))/(meff*R)
    # Floor force includes rolling resistance; conservative translational traction bound.
    atra=.5*9.81-.25/M
    accel=max(0.0,min(apitch,amotor,atra))
    assert (v == 0 and drive_available(0,11.1)<=resistance(0)) or abs(drive_available(v,11.1)-resistance(v))<1e-8
    arm_ratio=float(p['arm_gear_teeth'])/float(p['arm_pinion_teeth']) if 'arm_gear_teeth' in p and 'arm_pinion_teeth' in p else 1.0
    rows.append(dict(file=d['file'],arm_ratio=arm_ratio,both_arms_5_to_1=abs(arm_ratio-5)<1e-9,radius_m=R,gear=G,mass_kg=M,S=d['S'],speed_m_s=v,speed_km_h=3.6*v,speed_low_battery_m_s=ceiling(10.5),speed_full_battery_m_s=ceiling(12.6),accel_m_s2=accel,optimum_pitch_deg=theta,accel_motor_bound=amotor,lean_minus_deg=abs(d['lean_min']),lean_plus_deg=d['lean_max']))
result={'assumptions':dict(firmware_limits=False,artificial_pitch_limit=False,torque_reserve=False,shell_mass_kg=.382,rolling_force_N=.25,supply_V=11.1,driver_current_A=1.5,gear_efficiency=.8,bearing_damping_Nm_s=2e-4,air_density=1.2,drag_coefficient=.47,traction_coefficient=.5,lean='Inherited static estimates; centred shell; configured travel, no collision validation',scope='Separate quasi-steady maxima at neutral steering with ideal control; zero indicates insufficient restoring torque for assumed rolling resistance. Motor curve is an electrical approximation, not measured pull-out data.'),'rows':rows}
json.dump(result,open(ROOT/'performance_estimates.json','w'),indent=2)
for r in rows:print(f"{r['file']:32s} {r['speed_m_s']:.2f} m/s {r['speed_km_h']:.1f} km/h | {r['accel_m_s2']:.2f} m/s2 | pitch {r['optimum_pitch_deg']:.1f} | {r['lean_minus_deg']:.1f}/{r['lean_plus_deg']:.1f} | battery {r['speed_low_battery_m_s']:.2f}..{r['speed_full_battery_m_s']:.2f}")
