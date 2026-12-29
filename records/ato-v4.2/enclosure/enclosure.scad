// ============================================================
// TideForge · ESP32-S3 ATO V4.2 (98x98mm) 3D 打印外壳
// 坐标基准: PCB 左上角原点, X 向右, Y 向下 (与工程一致), Z 向上
// 所有 PCB 特征坐标取自 V4.2 最终导出包实测 (mm)
// 用法: openscad -o base.stl -D 'part="base"' enclosure.scad
//       openscad -o lid.stl  -D 'part="lid"'  enclosure.scad
//       openscad -o clamp.stl -D 'part="clamp"' enclosure.scad
// ============================================================

part = "base";          // base | lid | clamp | assembly

// ---- PCB 与配合 ----
pcb      = 98.0;        // PCB 外形 (实测 98.05, 取 98)
pcb_t    = 1.6;
gap      = 0.4;         // PCB 每侧配合间隙
wall     = 2.5;         // 壁厚
floor_t  = 2.5;         // 底厚
standoff = 5.0;         // 支柱高 (PCB 底距底板顶)
clear_z  = 20.0;        // PCB 顶面以上净空 (DevKit 叠层~17 + 余量)
lid_t    = 2.5;
overhang = 2.0;         // 盖檐外伸 (滴水边)

// ---- 安装孔 (PCB 坐标, M3 NPTH 3.2) ----
holes = [[4.5,4.5],[53.0,4.5],[4.5,93.5],[93.5,93.5]];  // H1 H2 H3 H4
post_od   = 7.0;
post_pilot= 2.5;        // M3 自攻塑料底孔 (H2 用尼龙螺钉, 远离天线)
pcb_screw = 3.2;        // 盖/PCB 过孔

// ---- 天线区 (PCB 坐标): 禁布 x61-90, y0.5-11.5; 模块天线外伸~5mm ----
ant_x0 = 60; ant_x1 = 91;
ant_bay = 6.0;          // 顶壁在 antenna 段额外内退, 保证 >=6mm 塑料净空

// ---- 出线 (PCB 坐标) ----
// 左边 x=7.2: 功率对 J4/5 J11/12 J13/14 J18/19, y 41.5-79.6
// 底边 y=92.3: 传感器/预留 J8 J9 J10 J6 J7 J20 J21 J15 J16 J17 J22 J23 J24, x 12-84
left_slot_y0 = 38; left_slot_y1 = 82;   // PCB y
bot_slot_x0  = 8;  bot_slot_x1  = 88;   // PCB x
slot_z0 = 10.1; slot_z1 = 18.1;         // 相对 PCB 底? 见下 (全局 z)
// DC 面板母座 (J3 在 PCB 13.5,16.5): 左壁圆孔
dc_y = 16.5; dc_d = 8.2; dc_z = 15.0;
// SW1 拨动开关 (PCB 35.5,16.5): 盖面操作槽
sw_x = 35.5; sw_y = 16.5; sw_l = 14; sw_w = 6;

// ---- 盖螺钉肋 (左右内壁, PCB 顶面以上) ----
rib_y = [25, 75];       // PCB y
rib_w = 4; rib_d = 3; rib_pilot = 2.5;

// ---- 散热槽 (侧壁上部, 盖檐遮蔽) ----
vent_n = 4; vent_l = 12; vent_w = 3;

// ============================================================
// 派生全局坐标 (外壳外角为 0,0,0)
// ============================================================
cav   = pcb + 2*gap;                 // 98.8 内腔
ox    = cav + 2*wall;                // 103.8 外形
oy    = ox;
pcbz0 = floor_t + standoff;          // PCB 底 z = 7.5
pcbz1 = pcbz0 + pcb_t;               // 9.1
wallh = pcbz1 + clear_z - floor_t;   // 26.6
topz  = floor_t + wallh;             // 29.1 壁顶/盖底
// PCB 局部 -> 全局
function gx(px) = wall + gap + px;   // +2.9
function gy(py) = wall + gap + py;
sz0 = pcbz1 + 1.0;                   // 出线槽底 10.1
sz1 = pcbz1 + 9.0;                   // 出线槽顶 18.1

$fn = 48;

// ---- 基本体 ----
module box(x0,y0,z0,x1,y1,z1){ translate([x0,y0,z0]) cube([x1-x0,y1-y0,z1-z0]); }
module tube(cx,cy,z0,z1,ro,ri){
  difference(){ cylinder(h=z1-z0, r=ro); translate([0,0,-1]) cylinder(h=z1-z0+2, r=ri); }
}

// ---- 底板 + 支柱 + 肋 ----
module floor_plate(){
  box(0,0,0, ox,oy,floor_t);
  // 支柱
  for(h=holes) translate([gx(h[0]),gy(h[1]),floor_t]) tube(0,0,0,standoff, post_od/2, post_pilot/2);
  // 盖肋 (左/右内壁, PCB 顶面以上)
  for(y=rib_y){
    box(wall, gy(y)-rib_w/2, pcbz1+1, wall+rib_d, gy(y)+rib_w/2, topz);
    box(ox-wall-rib_d, gy(y)-rib_w/2, pcbz1+1, ox-wall, gy(y)+rib_w/2, topz);
  }
}

// ---- 壁 (带开口) ----
module walls(){
  // 左壁 x:0..wall, 开口: 功率槽 + DC 圆孔
  difference(){
    box(0,0,floor_t, wall,oy,topz);
    // 功率槽
    box(-1, gy(left_slot_y0), sz0, wall+1, gy(left_slot_y1), sz1);
    // DC 圆孔 (沿 X 轴)
    translate([-1, gy(dc_y), dc_z]) rotate([0,90,0]) cylinder(h=wall+2, d=dc_d);
  }
  // 右壁 x:ox-wall..ox, 散热槽
  difference(){
    box(ox-wall,0,floor_t, ox,oy,topz);
    for(i=[0:vent_n-1])
      translate([ox-wall-1, 20+i*18, topz-7]) cube([wall+2, vent_l, vent_w]);
  }
  // 底壁 y:oy-wall..oy, 传感器槽
  difference(){
    box(0,oy-wall,floor_t, ox,oy,topz);
    box(gx(bot_slot_x0), oy-wall-1, sz0, gx(bot_slot_x1), oy+1, sz1);
  }
  // 顶壁 y:0..wall, 天线段内退成 bay
  // 非天线段
  box(0,0,floor_t, gx(ant_x0),wall,topz);
  box(gx(ant_x1),0,floor_t, ox,wall,topz);
  // 天线 bay: 壁外移到 y=-ant_bay..(wall-ant_bay)? 保证 PCB 边外 >=6mm
  // bay 内壁面 y = gy(0)-ant_bay = 2.9-6 = -3.1 ; 壁厚 2.5 -> 外 -5.6
  bay_in = gy(0) - ant_bay;
  box(gx(ant_x0), bay_in-wall, floor_t, gx(ant_x1), bay_in, topz);
  // bay 侧封 (连接正常顶壁与 bay 壁)
  box(gx(ant_x0)-wall, bay_in-wall, floor_t, gx(ant_x0), wall, topz);
  box(gx(ant_x1), bay_in-wall, floor_t, gx(ant_x1)+wall, wall, topz);
  // 左壁散热槽 (在功率槽上方)
  // (略, 右壁已开)
}

// ---- 底座 ----
module base(){
  floor_plate();
  walls();
  // 扎带锚槽 (底壁外侧两耳)
  for(x=[gx(bot_slot_x0)-3, gx(bot_slot_x1)+1])
    difference(){ box(x,oy-1, floor_t, x+3,oy+3, floor_t+6); box(x+0.8,oy+0.5,floor_t+2, x+2.2,oy+4,floor_t+4); }
}

// ---- 盖 ----
module lid(){
  lx = ox + 2*overhang; ly = oy + 2*overhang;
  difference(){
    union(){
      translate([-overhang,-overhang,topz]) cube([lx,ly,lid_t]);
      // 天线 bay 上方盖延伸
      translate([gx(ant_x0)-overhang, gy(0)-ant_bay-wall-overhang, topz])
        cube([gx(ant_x1)-gx(ant_x0)+2*overhang, ant_bay+wall+overhang, lid_t]);
      // 盖定位唇 (插入内腔 1.5mm)
      translate([wall+0.2, wall+0.2, topz-1.5]) cube([cav-0.4, cav-0.4, 1.5]);
    }
    // 盖螺钉过孔 (对准肋)
    for(y=rib_y){
      translate([wall+rib_d/2, gy(y), topz-2]) cylinder(h=lid_t+4, d=pcb_screw);
      translate([ox-wall-rib_d/2, gy(y), topz-2]) cylinder(h=lid_t+4, d=pcb_screw);
    }
    // SW1 操作槽
    translate([gx(sw_x)-sw_l/2, gy(sw_y)-sw_w/2, topz-2]) cube([sw_l,sw_w,lid_t+4]);
    // 天线区盖面散热 (塑料, 无金属)
    for(i=[0:2]) translate([gx(ant_x0)+8+i*9, gy(2), topz-2]) cube([4,8,lid_t+4]);
  }
}

// ---- 可选压线板 (底壁传感器槽用) ----
module clamp(){
  w = gx(bot_slot_x1)-gx(bot_slot_x0);
  difference(){
    cube([w, 8, 3]);
    for(i=[0:12]) translate([3+i*(w-6)/12, -1, 1]) cube([2,10,3]); // 梳齿
    translate([2,4,-1]) cylinder(h=5,d=3.2);
    translate([w-2,4,-1]) cylinder(h=5,d=3.2);
  }
}

// ---- 装配预览 (含 PCB 示意) ----
module assembly(){
  color("DimGray") base();
  color("Green") translate([gx(0),gy(0),pcbz0]) cube([pcb,pcb,pcb_t]);
  color("Silver",0.6) translate([0,0,0]) lid();
}

if(part=="base") base();
else if(part=="lid") lid();
else if(part=="clamp") clamp();
else assembly();