"""Paired coupons from production meshes. +Y in layout coordinates points forward."""
from itertools import product
from manifold3d import Mesh
import numpy as np
from mechanics import (lift_vectors, lift_sweep, M, out, cfg, layout, point, check, save, service, disk, shaft,
                       box, optics, test_slot, trimesh, sensor_cfg as sensor)

def read(side,name):
    m=trimesh.load(out/f'{side}-{name}.stl')
    assert m.body_count==1 and m.is_volume
    return M(Mesh(m.vertices.astype('f'),m.faces.astype('uint32')))

def desk(m,inverse=False):
    y=cfg['seat_y']
    z=cfg['floor']-cfg['seat_thickness']
    angle=cfg['tilt_deg']
    if inverse:
        return m.translate((0,y,0)).rotate((-angle,0,0)).translate((0,-y,z))
    return m.translate((0,y,-z)).rotate((angle,0,0)).translate((0,-y,0))

def check_ball_fit(side, centre, r, fixed):
    """Sensitivity of a seated ball to radial axle errors in a nominal housing."""
    az, tilt = np.deg2rad([sensor['az'][side], sensor['bearing_deg'][side]])
    axes = np.column_stack((-np.sin(az), np.cos(az), np.zeros(3)))
    rays = np.column_stack((np.cos(az)*np.cos(tilt), np.sin(az)*np.cos(tilt),
                            -np.sin(tilt)))
    # Aim at the same point relative to the housing, even if the ball
    # starts a little higher or lower. Then lift vertically.
    target = np.array([1.25 if side=='left' else -1.25, 0., 4.])
    lifts = np.array(lift_vectors())
    a, b = np.deg2rad([sensor['incline'][side],sensor['yaw'][side]])
    to_lens = np.array([np.sin(a)*np.cos(b),np.sin(a)*np.sin(b),-np.cos(a)])
    gaps, optical = [], []
    for dr in (-.05, 0., .05):
        # Ensure every triangle of the test mesh lies outside the true sphere.
        sphere = M.sphere(r+dr+.025,112)
        mesh = sphere.to_mesh()
        proxy = trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
        assert min(np.einsum('ij,ij->i',proxy.face_normals,proxy.triangles[:,0])) >= r+dr
        mid = sphere.translate(centre+target)
        check(lift_sweep(mid),fixed,'vertical ball path')
        for errors in product((-.15, 0., .15), repeat=3):
            wheel = (r+2+np.array(errors)[:,None])*rays
            offset = np.zeros(3)
            # Solve distance to each cylindrical race. All contacts must
            # remain on the 2 mm rolling surface, clear of its end faces.
            for _ in range(6):
                delta = wheel-offset
                axial = np.einsum('ij,ij->i',delta,axes)
                normal = delta-axial[:,None]*axes
                distance = np.linalg.norm(normal,axis=1)
                residual = distance-(r+dr+2)
                if max(abs(residual)) < 1e-9:
                    break
                offset += np.linalg.solve(normal/distance[:,None],residual)
            assert max(abs(residual)) < 1e-9 and max(abs(axial)) < 1
            # The lens is fixed. Intersect its original axis with the shifted
            # sphere, taking the root on the lens side of the ball.
            along = to_lens@offset
            surface = along+np.sqrt((r+dr)**2-offset@offset+along**2)
            optical.append(r+sensor['optical_gap']-surface)
            # Increasing distance to every axis along both straight segments.
            assert max(normal@(target-offset)) < 0
            delta = wheel-target
            radial = delta-np.einsum('ij,ij->i',delta,axes)[:,None]*axes
            assert np.max(radial@lifts.T) < 0
            seated = sphere.translate(centre+offset)
            gaps.append(seated.min_gap(fixed,1.))
            check(M.batch_hull([seated,mid]),fixed,('ball lift',side,errors,dr))
    print(side,'ball sensitivity cases',len(gaps),'min padded gap',round(min(gaps),4))
    print(side,'lens datum distance range, not a focus test',round(min(optical),3),round(max(optical),3))
    assert len(gaps)==81 and min(gaps)>.15

def trial(side):
    x,y=point(layout[side]['trackball'])
    r=cfg['ball_diameter'][side]/2
    z=sensor['centre_z'][side]
    crop=box(x,y-4,-20,2*r+44,2*r+20,42)
    tray=desk(read(side,'tray'),True)
    cover=read(side,'cover')
    lo=tray^crop
    hi=cover^crop
    # Exclude the thin remnant of the unrelated display rim.
    if side=='right':
        hi-=box(20,60,-20,14,70,42)
    top,bottom=hi,lo
    # Two locating pins and a third flat support. No fasteners in the cup.
    feet={'left':[(19.5,61),(79.5,60),(19.5,80)],
          'right':[(32,60),(96,60),(96,80)]}[side]
    for i,(u,v) in enumerate(feet):
        post=disk(u,v,-10.6,3.4,16.6)
        pad=disk(u,v,6,4,4.5)
        assert (post^lo).volume()>4 and (pad^hi).volume()>3,(side,i)
        check(post,hi,'post vs lid')
        check(pad,lo,'pad vs base')
        if i<2:
            post+=disk(u,v,6,1.5,2.5)
            bore=disk(u,v,5,1.65,14)
            if i==1:
                bore=M.batch_hull([bore.translate((dx,0,0)) for dx in (-.35,.35)])
            hi-=bore
            pad-=bore
        hi+=pad
        lo+=post
    check(lo,hi,'trial fit')
    # Entire centre volume (including all three sockets) is unmodified.
    keep=disk(x,y,-18,r+9,41)
    for a,b in ((top,hi),(bottom,lo)):
        assert (((a-b)+(b-a))^keep).volume()<1e-5
    module,lead=optics(side,r)
    entry=optics(side,r,0,True)
    at=(x,-y,cfg['floor'])
    check(lo,entry.translate(at),'sensor insertion')
    check(lo+hi,(module+lead).translate(at),'sensor fit')
    for lift in np.linspace(0,12,49):
        check(hi.translate((0,0,lift)),lo,'trial descent')
    ball=M.sphere(r+.10,112).translate((x,-y,z))
    mid=ball.translate((1.25 if side=='left' else -1.25,0,4))
    path=M.batch_hull([ball,mid])+lift_sweep(mid)
    check(path,lo+hi,'ball removal')
    check_ball_fit(side,np.array([x,-y,z]),r,tray+cover+read(side,'plate')+
                   (module+lead).translate(at))
    for a,t in zip(sensor['az'][side],sensor['bearing_deg'][side]):
        def pose(m):
            return m.translate((r+2,0,0)).rotate((0,t,0)).rotate((0,0,a)).translate((x,-y,z))
        test_slot(lo if t>0 else hi,pose)
        travel=pose(service())
        for radius,length in [(2.08,2.22),(.75,6.22)]:
            part=pose(shaft(-7,0,0,radius,length))
            travel+=M.batch_hull([part,part.translate((0,0,40))])
        check(travel,lo+hi,'bearing access')
    for part,name in [(lo,'base'),(hi,'top')]:
        # Common desk coordinates preserve the assembly transform in a CAD viewer.
        m=desk(part).translate((-x,y,0))
        save(m,f'{side}-ball-trial-{name}')
        actual=read(side,'ball-trial-'+name)
        assert abs(actual.volume()-m.volume())<.01
        restored=desk(actual.translate((x,-y,0)),True)
        original=tray if name=='base' else cover
        difference=((original-restored)+(restored-original))^keep
        assert difference.volume()<.02,(side,name,difference.volume())
    print(side,'three supports, ball path, lens fit and 49 lid positions OK')

if __name__=='__main__':
    for hand in ('left','right'):
        trial(hand)
