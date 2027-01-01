"""J3. The model shows the shoulder-contact limit, not a prescribed insertion depth."""
from manifold3d import Manifold as M
from display_mount import block, pin
from electronics import cfg

def seat(c, t):
    if t == 0:
        return M()
    x, ys = c['x_mm'], c['y_mm']
    strip = block(x-1.27,x+1.27,ys[0]-1.27,ys[-1]+1.27,0,t)
    for y in ys:
        strip -= pin(x,y,c['seat_bore_mm']/2,-.01,t+.01)
    return strip

def parts(t=None):
    c = cfg['display']['contact']
    x, ys, z = c['x_mm'], c['y_mm'], c['height_mm']
    low = z - c['header_mm']
    if t is None:
        t = c['socket_seat_mm']
    high = c['socket_mm']+t
    # 6604P: 0.45 collar, 3.00 moulding, 0.60 shoulder. 6604S: 3.00 moulding.
    def strip(z0):
        return block(x-1.27, x+1.27, ys[0]-1.27, ys[-1]+1.27, z0, z0+3)
    male = strip(z-3.45)
    female = strip(high-3)
    plugs, barrels = M(), M()
    for y in ys:
        def rod(r, a, b):
            return pin(x,y,r,a,b)
        # Simplified shoulders. Do not infer spring force or stop depth from this bore.
        male -= rod(.685,low,z)
        plugs += (rod(.685,low,z) + rod(.325,z,z+c['header_tail_mm'])
                  + rod(.235,low-c['contact_mm'],low))
        female -= rod(.62,0,high+.1)
        barrels += ((rod(.62,t,high) + rod(.255,t-c['socket_tail_mm'],t))
                    - rod(.26,t+.10,high+.10))
    return male, female, plugs, barrels, seat(c,t)

def solder():
    # Upper bound for the finished joints, not an instruction to fill this volume.
    c = cfg['display']['contact']
    return sum((pin(c['x_mm'],y,.75,10.4,11.10) for y in c['y_mm']),M())

def verify(pcb,under,display,fixings,check,plate):
    c = cfg['display']['contact']
    assert (c['type'],c['socket'],c['pads']) == ('6604P-40G-121','6604S-40',[7,8,13,14,15,16])
    assert len(c['y_mm']) == 6 and all(abs(y-5.18-i*2.54)<1e-6 for i,y in enumerate(c['y_mm']))
    t = c['socket_seat_mm']
    male, female, plugs, barrels, strip = parts()
    check(strip,barrels,'J3 seat bores')
    check(male+plugs,female+barrels,'J3 shoulder limit')
    top, base = male+plugs, female+barrels
    unit = top+base+strip+solder()
    check(unit,pcb+under+plate+fixings,'J3 to stack')
    check(unit,display,'J3 to LCD / TP row')
    # Continuous straight insertion sweep. The carrier and header move together.
    sweep = M.batch_hull([male, male.translate((0,0,12))])
    for y in c['y_mm']:
        for radius, z in ((.235, c['height_mm']-c['header_mm']-c['contact_mm']),
                          (.685, c['height_mm']-c['header_mm']), (.325, c['height_mm'])):
            sweep += pin(c['x_mm'], y, radius, z, c['height_mm']+14)
    check(sweep,base+strip+pcb+under+plate+fixings,'J3 straight extraction')
    gap = unit.min_gap(plate,2)
    engagement = t+c['socket_mm']-plugs.bounding_box()[2]
    shoulder = c['height_mm']-t-c['header_mm']-c['socket_mm']
    # Worst centred rectangular outline from the larger of the two body tolerances.
    x, y = c['x_mm'], sum(c['y_mm'])/6
    envelope = block(x-1.37,x+1.37,y-7.82,y+7.82,1.20,8.50)
    margin = envelope.min_gap(plate,1)
    check(envelope,under+plate+fixings,'J3 oversize envelope')
    # The mating stop is unknown. Bound the entire permitted seat range
    # against surrounding solids, independently of the internal spring geometry.
    max_t = c['socket_seat_limit_mm']
    socket_travel = M.batch_hull([female.translate((0,0,d-t)) for d in (0,max_t)])
    for yy in c['y_mm']:
        socket_travel += pin(x,yy,.62,0,max_t+c['socket_mm'])
        socket_travel += pin(x,yy,.255,-c['socket_tail_mm'],0)
    check(socket_travel+seat(c,max_t),pcb+under+plate+fixings+display,'J3 seat range')
    assert c['socket_tail_mm']-max_t-1.6 >= .80
    print('J3 plate nominal / oversized, engagement / shoulder, tails top / bottom',
          [round(v,3) for v in (gap,margin,engagement,shoulder,c['header_tail_mm']-1.6,
                                c['socket_tail_mm']-t-1.6)])
    assert gap>.40 and margin>.25 and abs(engagement-4)<1e-6 and abs(shoulder)<1e-6
    return unit
