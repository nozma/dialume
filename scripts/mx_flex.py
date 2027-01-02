"""Static, linear comparison of mirrored MX positions on the two Dialume halves.

All moduli and mount stiffnesses are scenario inputs, not measurements.
Run with the same environment as the mechanical checks. Units: N, mm.
"""
import argparse
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
import shapely as sh
import trimesh
import manifold3d as mm
from electronics import cfg, components, edge, layout, point, root

C = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
# Scale rotations to displacements at a 5 mm arm for the condensed systems.
ARM = 5.
SPACERS = cfg['right_spacers']['xy_mm']
PADS = [SPACERS[name] for name in ('A','B')]


def element(h, t, young, nu):
    """Square MITC4 bending and shear element. Dofs w, x slope, y slope."""
    d = young*t**3/(12*(1-nu**2)) * np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]])
    shear = 5/6*young*t/(2*(1+nu))
    k = np.zeros((12,12))
    sign = 2*C-1
    for x,y in .5 + sign/np.sqrt(12):
        dx = sign[:,0]*np.where(C[:,1], y, 1-y)/h
        dy = sign[:,1]*np.where(C[:,0], x, 1-x)/h
        b = np.zeros((3,12))
        b[0,1::3], b[1,2::3] = dx,dy
        b[2,1::3], b[2,2::3] = dy,dx
        # Interpolate transverse shear from the four edge midpoints.
        a = np.zeros((2,12))
        a[0,::3], a[1,::3] = dx,dy
        a[0,1::3], a[1,2::3] = -h*abs(dx)/2, -h*abs(dy)/2
        k += (b.T @ d @ b + shear*a.T @ a)*h*h/4
    eig = np.linalg.eigvalsh(k)
    assert np.max(abs(eig[:3])) < 1e-7 and eig[3] > 0
    u = np.c_[(C[:,0]*h)**2/2, C[:,0]*h, np.zeros(4)].ravel()
    assert np.isclose(u @ k @ u, h*h*d[0,0])
    return k


def outline(side, board, bridge=False):
    if board:
        holes = [sh.Point(p.x+x,p.y+y).buffer(drill/2) for p in components(side)
                 for _,_,x,y,_,_,drill,_ in p.pins if drill>0]
        return sh.Polygon(edge(side)) - sh.union_all(holes)
    mesh = trimesh.load(root/'mechanical'/f'{side}-plate.stl')
    assert mesh.is_volume and np.allclose(mesh.bounds[:,2], [3.5,5])
    solid = mm.Manifold(mm.Mesh(mesh.vertices.astype('f'),mesh.faces.astype('uint32')))
    poly = sh.Polygon()
    for loop in solid.slice(4.25).to_polygons():
        poly = poly.symmetric_difference(sh.Polygon(loop*[1,-1]))
    if side=='right' and bridge:
        # Comparison only. Keep the rounded rear end, the same bores and
        # screw relief, and restore the strip between the two tabs.
        strip=sh.box(-11.85,10,-5.25,57)
        for y in cfg['tadpole_y'][:2]:
            strip-=sh.Point(-8.85,y).buffer(1.5,quad_segs=16)
        strip-=sh.Point(-9.85,28).buffer(4.55,quad_segs=16)
        poly=poly.union(strip)
    return poly


def sites(side):
    data = layout[side]
    keys = [p for row in data['key_rows'] for p in row if p not in data['thumb_keys']]
    if side == 'left':
        keys = [p for p in keys if p != [6,.5]] + [[6,.5]]
    else:
        keys = [p for row in data['key_rows'] for p in reversed(row) if p not in data['thumb_keys']]
    assert len(keys) == (17 if side=='left' else 16)
    return np.array([point(p) for p in keys])


def reduce_sheet(side, board, h, bridge=False, poly=None):
    """Condense to six annular pad means and average contact planes at MX sites."""
    if poly is None: poly = outline(side,board,bridge)
    sh.prepare(poly)
    origin = np.array([-12.,0.])
    ij = np.indices((int(146/h)+3,int(86/h)+3)).reshape(2,-1).T - 2
    xy = origin+(ij+.5)*h
    mask = sh.contains_xy(poly,*xy.T)
    xy, ij = xy[mask], ij[mask]
    nodes, idx = np.unique((ij[:,None,:]+C).reshape(-1,2),axis=0,return_inverse=True)
    idx = idx.reshape(-1,4)
    pos = origin+nodes*h
    n = len(nodes)
    ext = layout[side].get('display',{}).get('case_extension_mm',0.)
    pads = [(x,y) for x in (-3.6-ext,127.6) for y in cfg['tadpole_y']]
    keys = sites(side)
    count = len(keys)
    if side=='right':
        keys = np.vstack([keys, [p[:2] for p in PADS]])
    cols = 3*len(keys)+(0 if board else 6)
    f = np.zeros((n,cols))
    # Least-squares opening plane. The first term distributes a centred
    # unit force with no residual moment, even for a clipped contact band.
    for i,(x,y) in enumerate(keys):
        delta = xy-[x,y]
        dist = np.max(abs(delta),axis=1)
        use = (dist <= 8.05) & (dist>=7.) if not board else (np.linalg.norm(delta,axis=1)<=6.5)
        if i>=count:
            # Contact annulus under the brass sleeve.
            use = np.linalg.norm(delta,axis=1) < cfg['right_spacers']['max_diameter_mm']/2
        a = np.c_[np.ones(use.sum()),delta[use]/ARM]
        w = a @ np.linalg.inv(a.T @ a)
        assert np.allclose(a.T @ w,np.eye(3))
        np.add.at(f[:,3*i:3*i+3],idx[use],w[:,None,:]/4)
    if not board:
        for i,p in enumerate(pads):
            r = np.linalg.norm(xy-p,axis=1)
            annulus = (r>=1.5)&(r<=2.5)
            assert annulus.sum()>=10
            np.add.at(f[:,i-6],idx[annulus],.25/annulus.sum())
    rigid = f.T @ np.c_[np.ones(n),(pos-[62,42])/64]
    t,young,nu = (1.6,16000,.3) if board else (1.5,2000,.35)
    dofs = (idx[:,:,None]*3+np.arange(3)).reshape(-1,12).astype('i')
    kel = element(h,t,young,nu)
    k = sp.coo_matrix((np.tile(kel.ravel(),len(ij)),
                      (np.repeat(dofs,12,axis=1).ravel(),np.tile(dofs,(1,12)).ravel())),
                      shape=(3*n,3*n)).tocsc()
    # Three numerical pins remove only rigid motion. Project their reactions
    # out of the reduced free-sheet stiffness before fitting the springs.
    free = np.ones(3*n,bool)
    for pt in [(0,0),(124,0),(0,84)]:
        free[3*np.argmin(np.linalg.norm(pos-pt,axis=1))] = False
    lu = splu(k[free][:,free],permc_spec='MMD_AT_PLUS_A')
    del k
    H = np.zeros((cols,cols))
    loads = sp.csr_matrix(f.T)
    for i in range(0,cols,6):
        rhs = np.zeros((3*n,min(6,cols-i)))
        rhs[::3] = f[:,i:i+6]
        rhs[free] = lu.solve(rhs[free])
        rhs[~free] = 0
        H[:,i:i+6] = loads @ rhs[::3]
    assert np.allclose(H,H.T,atol=1e-6)
    a = np.linalg.inv((H+H.T)/2+rigid @ rigid.T)
    b = a @ rigid
    stiffness = a-b @ np.linalg.solve(rigid.T @ b,b.T)
    assert np.max(abs(stiffness @ rigid)) < 1e-6
    assert np.linalg.eigvalsh(stiffness)[3]>0
    return (stiffness+stiffness.T)/2


def response(plate, pcb, links='', k=200., support=5., tilt=True, scale=1., load=.5, mismatch=None):
    """Vertical compliance and mean slopes, plate and PCB free except for mounts.

    Each spacer links two average displacements. Positive relative motion
    closes the gap. A negative reaction puts the fastener in tension.
    """
    nm = len(plate)-6
    assert nm == len(pcb)
    nk = 51 if nm == 51 else 48    # 17 MX on left, 16 on right
    n = (nm-nk)//3
    assert (not n and not links) or n == len(PADS)
    # Share the switch centre displacements, optionally share rotations.
    board = np.arange(nm)
    own = np.arange(nm)>=nk
    if not tilt:
        own |= np.arange(nm)%3 != 0
    board[own] = len(plate)+np.arange(own.sum())
    a = np.pad(plate,((0,own.sum()),(0,own.sum())))
    a[np.ix_(board,board)] += scale*pcb
    a[nm:nm+6,nm:nm+6] += support*np.eye(6)
    g = np.zeros((n,len(a)))
    springs = np.zeros(n)
    for i,name in enumerate(('A','B')):
        if not n:
            break
        j = nk+3*i
        g[i,j],g[i,board[j]] = 1,-1
        if name in links:
            springs[i] = k
    a += g.T @ (springs[:,None]*g)
    if mismatch is not None:
        # Installed stack too tall by mismatch (mm). No applied key load.
        force = springs*np.asarray(mismatch)
        initial = np.linalg.solve(a,-g.T @ force)
        return force+springs*(g @ initial)
    keys = np.arange(0,48,3)
    u = np.linalg.solve(a,np.eye(len(a))[:,keys]*load)
    assert np.allclose(u[nm:nm+6].sum(axis=0)*support,load)
    assert np.allclose(u[keys],u[keys].T)
    angle = np.degrees(np.hypot(u[keys+1],u[keys+2]).diagonal()/ARM)
    delta = g @ u
    return u[keys].diagonal(),angle,delta,springs[:,None]*delta


def report(s):
    preload = response(s['rp'],s['rb'],'AB',mismatch=[0.,.05])
    print('B high by 0.05 mm, preload A/B (N)', np.round(preload,4))
    for support,tilt,scale in [(5,True,1),(1,True,1),(20,True,1),(5,False,1),
                               (5,True,.5),(5,True,1.5)]:
        print('support N/mm, shared tilt, PCB modulus ratio',support,tilt,scale)
        opts = dict(support=support,tilt=tilt,scale=scale)
        left = response(s['lp'],s['lb'],**opts)[0]
        print('left mean', round(float(left.mean()),5))
        print('links k per joint | right mean, mean absolute difference, peak difference, inner row differences (mm), mean tilt (deg)')
        for links,k in [('',0),('A',200),('B',200),('AB',50),('AB',200),('AB',1000)]:
            z,angle,gap,force = response(s['rp'],s['rb'],links,k,**opts)
            d = z-left
            print(links or '-',k,np.round(np.r_[z.mean(),abs(d).mean(),abs(d).max(),
                                                d[[4,9,14]],angle.mean()],5))
            if k==0:
                before=z
                assert np.allclose(force,0)
            else:
                assert np.all(z<=before+1.e-7)
            if links=='AB' and k==200:
                print('tension peaks (N)',np.round(-force.min(axis=1),5))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step',type=float,choices=[.25,.5],default=.5)
    parser.add_argument('--bridge',action='store_true',help='Compare with a strip linking the display-side tabs')
    args = parser.parse_args()
    sheets = {}
    for side in ('left','right'):
        for board in (False,True):
            key = side[0]+('b' if board else 'p')
            sheets[key] = reduce_sheet(side,board,args.step,args.bridge)
    report(sheets)
