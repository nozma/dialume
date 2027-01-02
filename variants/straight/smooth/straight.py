"""Assembly envelope for the two 4-position headers and the connector PCB."""
from pathlib import Path
import sys
from manifold3d import CrossSection
from mechanics import disk,box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from link import outline,A as left_x,B as right_x,ys

def shape():
    pcb=CrossSection([(x,-y) for x,y in outline[::-1]]).extrude(.8).translate((0,0,-4.9))
    assert pcb.volume()>100
    for x in (left_x,right_x):
        pcb+=box(x,17.81,-4.1,2.,10.16,2.5)
        for y in ys:pcb+=disk(x,y,-7.1,.49,8.5)
    return pcb
