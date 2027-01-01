from clearance import box, disk, cfg

def shape(s,h):
    # One fixed U-shaped strip would share the two socket rows.
    x=cfg['trrs_x'][s]+1.9
    end=133.275 if s=='left' else -14.525
    z=-1.6-h
    pcb=box(x,11.255,z-.8,4.6,21.89,.8)+box((x+end)/2,19.5,z-.8,abs(end-x),5.4,.8)
    pins=box(x,5.56,z,2.1,10.16,h)
    for j in range(4):
        pins+=disk(x,1.75+2.54*j,z-3.3,.52,4.7+h+1.6)
    return pcb+pins
