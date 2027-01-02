"""Millimetre top views for sheet cutting. No kerf or tool-radius compensation."""
from collections import Counter
from pathlib import Path

import manifold3d as mm
import numpy as np
import shapely as sh
import trimesh

from electronics import components,point,layout

OUT = Path(__file__).resolve().parents[1] / 'mechanical'


def profile(mesh,thickness=1.50):
    assert mesh.is_volume and mesh.body_count == 1
    z = mesh.bounds[0,2]
    assert abs(mesh.extents[2]-thickness) < 1e-5
    part = mm.Manifold(mm.Mesh(mesh.vertices.astype('f'),mesh.faces.astype('uint32')))
    middle = part.slice(z+thickness/2)
    prism = middle.extrude(thickness).translate((0,0,z))
    assert (part-prism).volume()+(prism-part).volume() < .001
    poly = sh.Polygon()
    for ring in middle.to_polygons():
        poly = poly.symmetric_difference(sh.Polygon(ring))
    assert isinstance(poly,sh.Polygon) and poly.is_valid
    return poly


def dxf(poly):
    # R2000. Preserve CAD axes and the PCB datum. Circles use the nominal
    # radius, not the apothem of the polygonal STL bores.
    lines = []
    def emit(*values):
        for value in values:
            lines.append(str(value))
    emit(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,
         9,'$MEASUREMENT',70,1,0,'ENDSEC',0,'SECTION',2,'ENTITIES')
    circles = Counter()
    for i,ring in enumerate([poly.exterior,*poly.interiors]):
        pts = np.round(np.array(ring.simplify(.0001).coords)[:-1],5)
        assert len(pts) >= 3 and len(pts)==len(np.unique(pts,axis=0))
        center = (pts.min(0)+pts.max(0))/2
        radius = np.linalg.norm(pts-center,axis=1)
        circle = len(pts) in (48,64) and np.ptp(radius)<.0001
        emit(0,'CIRCLE' if circle else 'LWPOLYLINE',5,format(i+256,'X'),
             100,'AcDbEntity',8,0)
        if circle:
            r=round(float(radius.mean()),4)
            emit(100,'AcDbCircle',10,round(float(center[0]),5),20,round(float(center[1]),5),30,0,40,r)
            circles[2*r]+=1
        else:
            emit(100,'AcDbPolyline',90,len(pts),70,1)
            for x,y in pts:
                emit(10,f'{x:.5f}',20,f'{y:.5f}')
    emit(0,'ENDSEC',0,'EOF')
    return '\n'.join(lines)+'\n',circles


def verify_mx(poly,side):
    """Every main switch needs its own closed cutout, including left SW13."""
    holes = [sh.Polygon(ring) for ring in poly.interiors]
    thumbs={tuple(point(k)) for k in layout[side]['thumb_keys']}
    for switch in components(side):
        if not switch.value.startswith('MX-') or (switch.x,switch.y) in thumbs:
            continue
        x,y = switch.x,-switch.y
        opening = sh.box(x-7.05,y-7.05,x+7.05,y+7.05)
        assert any(hole.symmetric_difference(opening).area < .001 for hole in holes), (side,switch.ref)
        if side=='left' and switch.ref=='SW13':
            rim = sh.box(x-7.05,y-9,x+7.05,y-7.05) - sh.box(23.3,y-9,28.4,y-8.5)
            assert rim.difference(poly).area < .001, 'SW13 front rim below 1.45 mm'


def export(name,count,diameters,thickness=1.50):
    path = OUT/f'{name}.dxf'
    poly = profile(trimesh.load(path.with_suffix('.stl')),thickness)
    data,circles = dxf(poly)
    assert circles==Counter(diameters),circles
    assert len(poly.interiors)==count
    path.write_text(data,encoding='ascii')
    # Read the tool file back through a second parser, including its units,
    # closure, handedness and all internal cuts. Check each boundary both ways.
    drawing=trimesh.load_path(path)
    assert all(e.closed for e in drawing.entities) and len(drawing.entities)==count+1
    assert drawing.units in ('millimeters','mm'),drawing.units
    loops=[sh.Polygon(e.discrete(drawing.vertices)) for e in drawing.entities]
    assert len(loops)==count+1 and all(p.is_valid for p in loops)
    loops.sort(key=lambda p:p.area,reverse=True)
    actual=sh.Polygon(loops[0].exterior,[p.exterior for p in loops[1:]])
    assert actual.is_valid
    if name in ('left-plate','right-plate'):
        for shape in (poly,actual):
            verify_mx(shape,name.split('-')[0])
    error=actual.boundary.hausdorff_distance(poly.boundary)
    print(name, count, 'holes, max boundary deviation (mm)',round(error,5))
    assert error < .01


def switch_coupon():
    # Crop the actual rear left SW6 opening and its adjacent Tadpole tab.
    mesh = trimesh.load(OUT/'left-plate.stl')
    crop = profile(mesh).intersection(sh.box(104.5,-18.5,131,0))
    assert isinstance(crop,sh.Polygon) and len(crop.interiors)==2
    plate = trimesh.creation.extrude_polygon(crop,1.5,engine='earcut')
    plate.export(OUT/'left-MX-tab-test.stl')


if __name__=='__main__':
    switch_coupon()
    export('left-MX-tab-test',2,{3:1})
    export('left-plate',25,{3:6})
    export('right-plate',32,{3:6,2.3:6,2:2})
    export('right-display-plate-test',9,{2.3:5,2:2})
    export('right-M2-test',1,{2.3:1})
