"""Continuous cover and tray, in common PCB coordinates. Layout study only."""
from straight import shape
from clearance import *
from manifold3d import Mesh,CrossSection as CS
from functools import lru_cache
import trimesh as tm
A,B=126.8,139.75
C=(A+B)/2
def band(a,b,z,h,w=B-A):
    return box(C,(a+b)/2,z,w,b-a,h)
def ramp(right):
    # Take the right boundary from the actual glass-surround skin. Follow the
    # exterior from the rear fillet to the front lip, excluding the blind bores.
    cut=right.rotate((0,-90,0)).slice(B).simplify(.0001)
    p=-max(cut.to_polygons(),key=len)[:,::-1]
    p=np.roll(p,-np.argmax((p[:,0]<-2.7999)*p[:,1]),axis=0)
    p=p[:np.argmax((p[:,0]>87.9999)*p[:,1])+1]
    assert p[0,0]<-2.799 and p[-1,0]>87.999 and p[:,1].min()>9.65
    # Corresponding left hand rail has a 0.8 mm roundover at both ends.
    p=p[2:]
    p[0,0]=-2.8
    p=p[np.r_[np.diff(p[:,0])>0.0002,True]]
    q=p.copy()
    edge=np.where(p[:,0]<-1.751)[0]
    q[:,1]=10.5
    q[p[:,0]>87.19]=p[p[:,0]>87.19]
    for k in [*edge,edge[-1]+1]:
        beta=np.arccos(np.clip((-1.75-p[k,0])/1.05,0,1))
        q[k]=[-2-.8*np.cos(beta),9.7+.8*np.sin(beta)]
    n=64
    stations=[]
    for i in range(n+1):
        t=i/n
        # Match the flat left edge and the tangent of the sloped display at right.
        a=t*t*(3-2*t)
        b=a+1.60*t*t*(t-1)
        r=q+(p-q)*[a,b]
        row=[(A+t*(B-A),-y,z) for y,z in r]
        row.extend([(row[-1][0],row[-1][1],9.3),(row[0][0],row[0][1],9.3)])
        stations.append(row)
    v=np.array(stations).reshape(-1,3).tolist()
    m=len(row)
    f=[]
    for i in range(n):
        for j in range(m):
            l=i*m+j
            u=i*m+(j+1)%m
            f.extend([[l,u,l+m],[u,u+m,l+m]])
    for i in (0,n):
        idx=len(v)
        v.append([A+(B-A)*i/n,-44,9.45])
        for j in range(m):
            tri=[idx,i*m+j,i*m+(j+1)%m]
            f.append(tri[::-1] if i==0 else tri)
    surf=tm.Trimesh(v,f,process=True)
    if surf.volume<0:surf.invert()

    assert surf.is_volume
    out=M(Mesh(surf.vertices.astype('f'),surf.faces.astype('uint32')))
    assert out.volume()>1100
    return out
@lru_cache(maxsize=1)
def generated():
    tray=M()
    cover=M()
    for i,s in enumerate(('left','right')):
        from mechanics import half
        tr,lid,*_=half(s,straight=True)
        tray+=tr.translate((147.8*i,0,0))
        lid=lid.translate((147.8*i,0,0))
        cover+=lid
    # Continue the original lower edge radius and the inclined desktop plane.
    # Derive the profile at a station away from openings, filling screw holes first.
    blank=tray+band(-.2,81,-11,10,7)
    for y in (3,28,62):
        base=desk(box(C,0,0,50,250,65),True)
        blank+=disk(128.6,y,-18,2.78,18)^base
    section=blank.rotate((0,-90,0)).slice(127.0)
    # Clip the template below the support faces and above the floor.
    low=(section^CS.square((32,110)).translate((-0.15,-99))).extrude(B-A).rotate((0,90,0)).translate((A,0,0))
    extra=low+band(-2.8,88,.10,.30)+band(-2.8,88,.25,5.25,3.55)+band(-2.8,-.9,.25,6)+band(85,88,.25,6)
    for x in (128.6,137.95):
        for y in (3,28,62):
            extra-=disk(x,y,-22,1.45,29)+disk(x,y,-22,2.7,14.3)
    tray+=extra
    tray-=band(16,23,-10.35,23,23)
    # Recess just the two JB1 pin rows. The header ends at Z -7.10.
    for x in (left_x,right_x):
        tray-=box(x,(ys[0]+ys[-1])/2,-8.15,3.6,12.0,4.)
    # Replace the rolled outside corners above the centreline, retaining
    # insert depth, blind holes, and the original flat mating surfaces.
    cover-=band(-4,90,9.35,14)
    centre=band(-2.8,88,6.4,2.975)+band(-.5,84,5.5,1.1)
    centre+=ramp(lid)
    for x in (128.6,137.95):
        for y in (3,28,62):centre-=disk(x,y,4.5,1.65,4.65)
    for x in (127.6,138.95):
        for y in cfg['tadpole_y']:centre-=disk(x,y,4,1.525,6)
    cover+=centre
    return tray,cover
@lru_cache(maxsize=1)
def assembly():
    """Use the actual project STL meshes in the viewer and assembly checks."""
    solids=[]
    for name in ("tray","cover"):
        obj=tm.load(Path(__file__).with_name('smooth-'+name+'.stl'))
        assert obj.is_volume and obj.body_count==1
        local=M(Mesh(obj.vertices.astype("f"),obj.faces.astype("uint32")))
        solids.append(desk(local,True))
    return tuple(solids)
def joined():return assembly()[0]
def top():return assembly()[1]
if __name__=='__main__':
    tray,lid=assembly()
    for n,o in [('tray',tray),('cover',lid)]:
        print(n,o.status(),o.volume(),len(o.decompose()),[(round(m.volume(),6),m.bounding_box()) for m in o.decompose()][:3])
        mesh=desk(o).to_mesh()
        w=tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
        print('volume',w.is_volume,w.is_watertight,w.body_count)
    a=tray^lid
    print('intersect',a.volume(),a.bounding_box())
