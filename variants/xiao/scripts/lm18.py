"""LM18-LSI mechanical reference, mm. Origin at tracked surface, +Y rear.
PixArt PMS0039 R1.03 Fig.1-2. Estimated registration checked against
https://github.com/ziteh/kicad-lib/blob/2a0bb6ea34805bef159dfde1526efb37b0f1a114/3d/models/Lens_LM18-LSI.py
No optical prescription. Keep-out and display geometry are separate.
"""
from manifold3d import Manifold as M

GAP=2.40
TIP=GAP+5.95+1.75
POSTS=((-3.37,3.682),(3.18,-6.638))
CENTRE=-1.05

def lens(clearance=None):
    def slab(x,y,start,end,w,l):
        return M.cube((w,l,end-start),True).translate((x,y,-(start+end)/2))
    if clearance is not None:
        c=clearance
        # Includes the hand-measured STEP, residual gate and location margin.
        part=slab(0,CENTRE,GAP-c,8.35+c,8.85+2*c,13.60+2*c)
        for x,y in POSTS:
            part+=slab(x,y,8.2,TIP+.15+c,1.6+2*c,1.6+2*c)
        return part
    # Simplified flange and seating rails. The centre recess is illustrative.
    part=slab(0,CENTRE,GAP,GAP+3.4,8.25,12.9)
    part-=slab(0,-1.99,2.2,2.9,5.75,8.8)
    for x in (-3.7,3.7):
        part+=slab(x,CENTRE,5.7,8.35,.85,12.9)
    for x,y in POSTS:
        part+=M.cylinder(2.0,.45,.45,32).translate((x,y,-TIP))
    return part

if __name__ == '__main__':
    # STEP pin 1 and PCB pin 1 are expressed in different bases.
    for (x,y),(u,v) in zip(POSTS,((6.67,3.37),(-3.65,-3.18))):
        assert abs(x+v)<1e-6 and abs(y-(u-(6.168-3.18)))<1e-6
    nominal=lens()
    assert len(nominal.decompose())==1
    assert (nominal-lens(0)).volume()<1e-6
    from electronics import edge
    from manifold3d import CrossSection
    board=CrossSection([[(x-8,y-6) for x,y in edge('sensor')[:-1]]]).extrude(1.6).translate((0,0,-7.4))
    assert board.volume()>350
    assert (board^nominal).volume()<1e-6
    print('LM18 registration and nominal PCB opening OK')
