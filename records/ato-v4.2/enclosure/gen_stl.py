#!/usr/bin/env python3
"""TideForge ATO V4.2 外壳 STL 生成器 (manifold3d CSG + trimesh)。
与 enclosure.scad 同坐标同参数。运行: python3 gen_stl.py
输出: base.stl / lid.stl / clamp.stl (+ watertight 校验)
"""
import numpy as np
import trimesh
from manifold3d import Manifold

SEG = 64

# ---- 参数 (mm) ----
pcb=98.0; pcb_t=1.6; gap=0.4; wall=2.5; floor_t=2.5
standoff=5.0; clear_z=20.0; lid_t=2.5; overhang=2.0
holes=[[4.5,4.5],[53.0,4.5],[4.5,93.5],[93.5,93.5]]
post_od=7.0; post_pilot=2.5; pcb_screw=3.2
ant_x0=60; ant_x1=91; ant_bay=6.0
left_slot_y0=38; left_slot_y1=82
bot_slot_x0=8; bot_slot_x1=88
dc_y=16.5; dc_d=8.2; dc_z=15.0
sw_x=35.5; sw_y=16.5; sw_l=14; sw_w=6
rib_y=[25,75]; rib_w=4; rib_d=3; rib_pilot=2.5
vent_n=4; vent_l=12; vent_w=3

cav=pcb+2*gap; ox=cav+2*wall; oy=ox
pcbz0=floor_t+standoff; pcbz1=pcbz0+pcb_t
wallh=pcbz1+clear_z-floor_t; topz=floor_t+wallh
gx=lambda px: wall+gap+px
gy=lambda py: wall+gap+py
sz0=pcbz1+1.0; sz1=pcbz1+9.0

def box(x0,y0,z0,x1,y1,z1):
    return Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def cylz(cx,cy,z0,z1,d):
    return Manifold.cylinder(z1-z0, d/2, d/2, SEG).translate([cx,cy,z0])
def cylx(cx,cy,cz,h,d):
    return Manifold.cylinder(h, d/2, d/2, SEG).rotate([0,90,0]).translate([cx,cy,cz])
def tube(cx,cy,z0,z1,od,id_):
    return cylz(cx,cy,z0,z1,od) - cylz(cx,cy,z0-1,z1+1,id_)
def U(*ms):
    r=ms[0]
    for m in ms[1:]: r=r+m
    return r

def floor_plate():
    parts=[box(0,0,0,ox,oy,floor_t)]
    for h in holes:
        parts.append(tube(gx(h[0]),gy(h[1]),floor_t,floor_t+standoff,post_od,post_pilot))
    for y in rib_y:
        parts.append(box(wall, gy(y)-rib_w/2, pcbz1+1, wall+rib_d, gy(y)+rib_w/2, topz))
        parts.append(box(ox-wall-rib_d, gy(y)-rib_w/2, pcbz1+1, ox-wall, gy(y)+rib_w/2, topz))
    return U(*parts)

def walls():
    # 左壁
    left=box(0,0,floor_t,wall,oy,topz)
    left=left - box(-1,gy(left_slot_y0),sz0,wall+1,gy(left_slot_y1),sz1)
    left=left - cylx(-1,gy(dc_y),dc_z,wall+2,dc_d)
    # 右壁 + 散热
    right=box(ox-wall,0,floor_t,ox,oy,topz)
    for i in range(vent_n):
        right=right - box(ox-wall-1,20+i*18,topz-7,ox+1,20+i*18+vent_l,topz-7+vent_w)
    # 底壁 + 传感器槽
    bot=box(0,oy-wall,floor_t,ox,oy,topz)
    bot=bot - box(gx(bot_slot_x0),oy-wall-1,sz0,gx(bot_slot_x1),oy+1,sz1)
    # 顶壁 + 天线 bay
    bay_in=gy(0)-ant_bay
    top=U(box(0,0,floor_t,gx(ant_x0),wall,topz),
          box(gx(ant_x1),0,floor_t,ox,wall,topz),
          box(gx(ant_x0),bay_in-wall,floor_t,gx(ant_x1),bay_in,topz),
          box(gx(ant_x0)-wall,bay_in-wall,floor_t,gx(ant_x0),wall,topz),
          box(gx(ant_x1),bay_in-wall,floor_t,gx(ant_x1)+wall,wall,topz))
    return U(left,right,bot,top)

def base():
    b=floor_plate()+walls()
    for x in [gx(bot_slot_x0)-3, gx(bot_slot_x1)+1]:
        ear=box(x,oy-1,floor_t,x+3,oy+3,floor_t+6) - box(x+0.8,oy+0.5,floor_t+2,x+2.2,oy+4,floor_t+4)
        b=b+ear
    return b

def lid():
    lx=ox+2*overhang; ly=oy+2*overhang
    body=box(-overhang,-overhang,topz,ox+overhang,oy+overhang,topz+lid_t)
    bay_cover=box(gx(ant_x0)-overhang, gy(0)-ant_bay-wall-overhang, topz,
                  gx(ant_x1)+overhang, gy(0)+0, topz+lid_t)
    lip=box(wall+0.2,wall+0.2,topz-1.5,wall+0.2+cav-0.4,wall+0.2+cav-0.4,topz)
    L=U(body,bay_cover,lip)
    for y in rib_y:
        L=L - cylz(wall+rib_d/2,gy(y),topz-2,topz+lid_t+2,pcb_screw)
        L=L - cylz(ox-wall-rib_d/2,gy(y),topz-2,topz+lid_t+2,pcb_screw)
    L=L - box(gx(sw_x)-sw_l/2,gy(sw_y)-sw_w/2,topz-2,gx(sw_x)+sw_l/2,gy(sw_y)+sw_w/2,topz+lid_t+2)
    for i in range(3):
        L=L - box(gx(ant_x0)+8+i*9,gy(2),topz-2,gx(ant_x0)+8+i*9+4,gy(2)+8,topz+lid_t+2)
    return L

def clamp():
    w=gx(bot_slot_x1)-gx(bot_slot_x0)
    c=box(0,0,0,w,8,3)
    for i in range(13):
        c=c - box(3+i*(w-6)/12,-1,1,3+i*(w-6)/12+2,9,4)
    c=c - cylz(2,4,-1,4,3.2) - cylz(w-2,4,-1,4,3.2)
    return c

def to_trimesh(m):
    mesh=m.to_mesh()
    v=np.array(mesh.vert_properties)[:, :3]
    f=np.array(mesh.tri_verts)
    return trimesh.Trimesh(vertices=v, faces=f, process=True)

if __name__=="__main__":
    import os
    out=os.path.dirname(os.path.abspath(__file__))
    for name,fn in [("base",base),("lid",lid),("clamp",clamp)]:
        tm=to_trimesh(fn())
        tm.export(os.path.join(out,f"{name}.stl"))
        print(f"{name}.stl  watertight={tm.is_watertight}  "
              f"bbox={np.round(tm.bounds[1]-tm.bounds[0],2)}  vol={tm.volume/1000:.1f}cm3")