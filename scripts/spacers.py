"""M2 fit coupon and checks against the exported plate and PCB."""
import re
import shapely as sh
import trimesh
from manifold3d import Mesh
from mechanics import M, cfg, out, root, box, save
from electronics import components, edge, is_sensor_supply

spec = cfg['right_spacers']
centres = spec['xy_mm']


def read_part(name):
    mesh = trimesh.load(out/f'right-{name}.stl')
    assert mesh.body_count == 1 and mesh.is_volume
    return M(Mesh(mesh.vertices.astype('f'),mesh.faces.astype('uint32')))


def coupon():
    # Exact rear seat A including the plate edge and nearby slot.
    plate = read_part('plate')
    piece = plate ^ box(3.75,3.8,3,11,7.6,3)
    save(piece.translate((0,0,-3.5)),'right-M2-test')
    copy = read_part('M2-test').translate((0,0,3.5))
    assert (piece-copy).volume()+(copy-piece).volume()<1e-4


def rectangle(x,y,w,h):
    return sh.box(x-w/2,y-h/2,x+w/2,y+h/2)


def clearances():
    # Check pads on either side, independent of the router and zone rules.
    pcb = sh.Polygon(edge('right'))
    items = [('PCB edge',pcb.boundary)]
    copper = []
    holes = []
    for p in components('right'):
        if p.ref in ('H1','H2'):
            holes.append((p.x,p.y,p.pins[0][6]))
            continue
        for _,_,x,y,w,h,_,_ in p.pins:
            copper.append((p.ref,rectangle(p.x+x,p.y+y,w,h)))
        if p.ref in ('J1','J2') or is_sensor_supply(p.ref):
            continue
        if p.ref.startswith('SW'):
            items.append((p.ref,rectangle(p.x,p.y,15.6,15.6)))
        elif p.ref=='U1':
            # The module sits under screw B. Check both header rows and vertical clearance.
            from mcu_fit import boxes
            from mechanics import link_hardware
            for _,_,cx,cy,z,w,h,t in boxes('right'):
                solid=box(cx,cy,z,w,h,t)
                for sx,sy in centres.values():
                    shaft,top,base=link_hardware(sx,sy)
                    assert (shaft+top+base).min_gap(solid,2)>.5
        elif p.ref.startswith(('U','Q')):
            items.append((p.ref,rectangle(p.x,p.y,3.8,3.1)))
        elif p.ref.startswith(('R','C')) or p.ref=='D91':
            items.append((p.ref,rectangle(p.x,p.y,2.5,1.5)))
    # Dialume generator uses a 25 mm sheet offset for both axes.
    text = (root/'hardware/right/dialume.kicad_pcb').read_text()
    zones = [row for row in text.splitlines() if '(keepout(' in row]
    assert len(zones)==len(centres)
    for row,(x,y) in zip(zones,centres.values()):
        assert '(layers "F.Cu" "B.Cu")' in row
        for kind in ('tracks','vias','copperpour'):
            assert '('+kind+' not_allowed)' in row
        poly = sh.Polygon([(float(a)-25,float(b)-25)
                           for a,b in re.findall(r'\(xy (\S+) ([^)]+)\)',row)])
        pt = sh.Point(x,y)
        assert poly.contains(pt)
        assert pt.distance(poly.boundary)>=spec['keepout_radius_mm']-1e-5
    vias = re.findall(r'\(via\(at (\S+) ([^)]+)\)\(size ([^)]+)',text)
    assert len(vias) == text.count('(via(') > 0
    for x,y,d in vias:
        copper.append(('via',sh.Point(float(x)-25,float(y)-25).buffer(float(d)/2)))
    assert holes==[(x,y,spec['bore_mm']) for x,y in centres.values()]
    tracks = re.findall(r'\(segment\(start (\S+) ([^)]+)\)\(end (\S+) ([^)]+)\)\(width ([^)]+)\)',text)
    assert len(tracks) == text.count('(segment(') > 0
    for x,y,a,b,w in tracks:
        line = sh.LineString([(float(x)-25,float(y)-25),(float(a)-25,float(b)-25)])
        copper.append(('track',line.buffer(float(w)/2,quad_segs=64)))
    labels = re.findall(r'\(gr_text "([^"]+)" \(at (\S+) ([^)]+)\) \(layer "F.SilkS"',text)
    assert len(labels)>0 and any(t=='GND' for t,_,_ in labels)
    for t,x,y in labels:
        items.append(('silk '+t,rectangle(float(x)-25,float(y)-25,len(t)*.93+.22,1.25)))
    for x,y in re.findall(r'\(gr_circle\(center (\S+) ([^)]+)',text):
        items.append(('dot',sh.Point(float(x)-25,float(y)-25).buffer(.32)))
    d = spec['max_diameter_mm']
    for name,(x,y) in centres.items():
        pt = sh.Point(x,y)
        assert pcb.contains(pt)
        gap,what = min((pt.distance(obj),ref) for ref,obj in copper)
        print(name,'copper radius',round(gap,3),what)
        assert gap >= spec['keepout_radius_mm']-1e-5
        distances = sorted((pt.distance(obj)-d/2,ref) for ref,obj in items)
        print(name,'nearest in mm',[(ref,round(a,3)) for a,ref in distances[:3]])
        assert distances[0][0] >= .50, distances[:3]


if __name__=='__main__':
    coupon()
    clearances()
