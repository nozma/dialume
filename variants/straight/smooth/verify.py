from body import *
tray,lid=assembly()
assert abs((tray^lid).volume())<1e-4
for name,o in [('tray',tray),('cover',lid)]:
    w=desk(o).to_mesh()
    m=tm.Trimesh(w.vert_properties[:,:3],w.tri_verts)
    assert m.is_volume and m.is_watertight and m.body_count==1
    print(name,'valid',m.extents.round(3))
    m.export('smooth-'+name+'.stl')
    back=tm.load('smooth-'+name+'.stl')
    assert back.is_volume and back.body_count==1
for i,s in enumerate(('left','right')):
    x=147.8*i
    plate=read(s,'plate').translate((x,0,0))
    slot=box(C,42.5,-20,25,96,38)
    tab=plate^slot
    wall=tray^slot
    roof=lid^slot
    for mount in (127.6,138.95)[i:i+1]:
        for y in cfg['tadpole_y']:
            assert (disk(mount,y,5,1.525,5)^lid).volume()<1e-5
            assert (disk(mount,y,10.01,1.50,.478)-lid).volume()<1e-5
    for fast in (128.6,137.95)[i:i+1]:
        for y in (3,28,62):
            assert (disk(fast,y,5.5,1.65,3.65)^lid).volume()<1e-5
            assert (disk(fast,y,-20,1.44,25.5)^tray).volume()<1e-5
            assert (disk(fast,y,-20,2.68,12.29)^tray).volume()<1e-5
    print(s,'insert bores and support sockets OK')
    print('bearing stops',len((plate.translate((0,0,.01))^lid).decompose()))
    assert len((plate.translate((0,0,.01))^lid).decompose())==6
    for name,part in [('rigid',shape(s,2.5)),('flex',sum(module(s),M()))]:
        local=part.translate((x,0,0))
        print(s,name,'case clearance',min(local.translate(p).min_gap(wall,3) for p in product([-.35,0,.35],repeat=3)))
    for p in product([-.35,0,.35],repeat=3):
        moved=tab.translate(p)
        assert abs((moved^wall).volume())<1e-5,(s,p,(moved^wall).volume(),(moved^wall).bounding_box())
        if p[2]<=0:assert abs((moved^roof).volume())<1e-5
        else:
            stops=merge(box((127.6,138.95)[i],y,5,6,7,1) for y in cfg['tadpole_y'])
            assert ((moved^roof)-stops).volume()<1e-5
    print(s,'tab checks 27 poses OK')
