"""Build the socket seat cutting profile and the OFF-BOARD tail trim guide."""
import argparse
import math
import trimesh
from display_leads import seat
from display_mount import block,pin
from electronics import cfg
from flat_plates import OUT,export

C = cfg['display']['contact']


def thickness(gap, stack, tail, pcb):
    """All measurements use seating faces, never the ends of the leads."""
    if not all(math.isfinite(v) and v > 0 for v in (gap, stack, tail, pcb)):
        raise ValueError('Expected positive measurements in mm')
    t = round(gap-stack, 6)
    if not 0 <= t <= C['socket_seat_limit_mm'] or round(tail-t-pcb,6) < .80:
        raise ValueError('Stop: seat out of range or exposed socket tail below 0.80 mm')
    return t


def generate():
    x,ys = C['x_mm'], C['y_mm']
    # Only the DXF profile is supplied for the seat. Actual gauge is measured per pair.
    def save(shape,name,hole,height):
        mesh=shape.to_mesh()
        part=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
        assert part.is_volume and part.body_count==1
        part.apply_translation(-part.bounds[0])
        part.export(OUT/(name+'.stl'))
        export(name,6,{hole:6},height)
    guide = block(x-5,x+5,ys[0]-4,ys[-1]+4,0,C['header_tail_mm'])
    for y in ys:
        guide -= pin(x,y,.475,-.1,C['header_tail_mm']+.1)
    save(guide,'right-J3-trim-guide',.95,C['header_tail_mm'])
    from flat_plates import dxf
    from shapely.geometry import box,Point
    strip=box(0,0,2.54,15.24)
    for y in ys:
        strip=strip.difference(Point(1.27,y-ys[0]+1.27).buffer(C['seat_bore_mm']/2,quad_segs=16))
    data,circles=dxf(strip)
    assert circles=={C['seat_bore_mm']:6}
    path=OUT/'right-J3-6604S-seat.dxf'
    path.write_text(data,encoding='ascii')
    drawing=trimesh.load_path(path)
    assert len(drawing.entities)==7 and all(e.closed for e in drawing.entities)
    assert drawing.units in ('millimeters','mm')
    from shapely.geometry import Polygon
    rings=sorted((Polygon(e.discrete(drawing.vertices)) for e in drawing.entities),key=lambda r:r.area)
    actual=Polygon(rings[-1].exterior,[r.exterior for r in rings[:-1]])
    assert actual.is_valid and actual.boundary.hausdorff_distance(strip.boundary)<.01
    slab=seat(C,C['socket_seat_mm'])
    assert abs(slab.volume()/C['socket_seat_mm']-actual.area)<.03
    print('Seat profile and guide OK')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit',nargs=4,type=float,metavar=('BOARD_GAP','MATED_HEIGHT','SOCKET_TAIL','PCB'))
    args=parser.parse_args()
    if args.fit:
        try:
            t=thickness(*args.fit)
        except ValueError as err:
            parser.error(str(err))
        print(f'Seat {t:.3f} mm. Verify full mating, parallel support and six separate contacts on coupons.')
    else:
        generate()
