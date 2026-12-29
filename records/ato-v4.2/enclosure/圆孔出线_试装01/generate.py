#!/usr/bin/env python3
"""Generate the ATO V4.2 printed enclosure and verify its nominal fits."""

from pathlib import Path
import json

import cadquery as cq

OUTPUT = Path(__file__).resolve().parent
# Measure the widest part of the jacket or threaded panel neck before changing.
TWO_CORE_OD = 4.0
THREE_CORE_OD = 5.0
DC_THREAD_OD = 8.0
CABLE_CLEARANCE = 0.5
DC_CLEARANCE = 0.3

PCB = 98.0
PCB_THICKNESS = 1.6
PCB_HOLES = [(4.5, 4.5), (53.0, 4.5), (4.5, 93.5), (93.5, 93.5)]
PCB_HOLE_D = 3.2
WALL = 2.4
FLOOR = 2.6
POST_HEIGHT = 5.4
POST_D = 7.8
COVER_POST_D = 8.0
COVER_POST_STEM_D = 6.8
INSERT_OUTER_D = 4.5
INSERT_LENGTH = 4.0
INSERT_BORE_D = 4.1
INSERT_LEAD_IN = 0.35
PCB_INSERT_DEPTH = 5.2
COVER_INSERT_DEPTH = 6.2
PCB_SCREW_LENGTH = 6.0
COVER_SCREW_LENGTH = 8.0
LEFT_GAP, RIGHT_GAP = 10.0, 0.8
TOP_GAP, BOTTOM_GAP = 8.0, 7.0
WIDTH = PCB + 2 * WALL + LEFT_GAP + RIGHT_GAP
LENGTH = PCB + 2 * WALL + TOP_GAP + BOTTOM_GAP
PCB_X, PCB_Y = WALL + LEFT_GAP, WALL + TOP_GAP
PCB_Z = FLOOR + POST_HEIGHT
RIM = 32.0
LID_THICKNESS = 2.8
OVERHANG = 0.6
LIP_GAP = 0.35
LIP_HEIGHT = 1.4
CABLE_Z = 13.5
DC_Z = 17.5
DC_Y = PCB_Y + 16.5
EDGE_CHAMFER = 0.35

# Port axis coordinates are derived from the group centers on the ordered PCB.
LEFT_PORTS = [
    ("VALVE", 44.05, TWO_CORE_OD),
    ("PUMP 1", 55.05, TWO_CORE_OD),
    ("PUMP 2", 66.05, TWO_CORE_OD),
    ("AUX", 77.05, TWO_CORE_OD),
]
BOTTOM_PORTS = [
    ("OPT", 18.0, THREE_CORE_OD),
    ("FLOAT", 33.0, TWO_CORE_OD),
    ("HIGH", 45.0, TWO_CORE_OD),
    ("TEMP", 60.0, THREE_CORE_OD),
]
COVER_POSTS = [(7.0, 6.0), (WIDTH - 7.0, 6.0),
               (7.0, LENGTH - 5.6), (WIDTH - 7.0, LENGTH - 5.6)]


def box(x0, y0, z0, x1, y1, z1):
    return cq.Solid.makeBox(x1-x0, y1-y0, z1-z0, cq.Vector(x0, y0, z0))


def cylinder(diameter, length, origin, axis=(0, 0, 1)):
    return cq.Solid.makeCylinder(diameter/2, length, cq.Vector(*origin), cq.Vector(*axis))


def rounded_plate(x, y, z, width, depth, height, radius):
    return (cq.Workplane("XY").box(width, depth, height, centered=False)
            .edges("|Z").fillet(radius).val().translate((x, y, z)))


def wall_port(diameter, center, direction, thickness=WALL, chamfer=0.0):
    origin = cq.Vector(*center)
    axis = cq.Vector(*direction)
    opening = cq.Solid.makeCylinder(diameter/2, thickness+2, origin-axis, axis)
    if chamfer:
        radius = diameter/2
        start = cq.Solid.makeCone(radius+chamfer+0.05, radius, chamfer+0.05,
                                  origin-axis*0.05, axis)
        end = cq.Solid.makeCone(radius, radius+chamfer+0.05, chamfer+0.05,
                                origin+axis*(thickness-chamfer), axis)
        opening = opening.fuse(start, end)
    return opening


def insert_socket(x, y, top, depth, diameter=INSERT_BORE_D):
    bore = cylinder(diameter, depth+0.1, (x, y, top-depth))
    lead = cq.Solid.makeCone(
        diameter/2, diameter/2+INSERT_LEAD_IN+0.05, INSERT_LEAD_IN+0.05,
        cq.Vector(x, y, top-INSERT_LEAD_IN),
    )
    return bore.fuse(lead)


def base_model():
    outer = rounded_plate(0, 0, 0, WIDTH, LENGTH, RIM, 3.2)
    cavity = rounded_plate(WALL, WALL, FLOOR, WIDTH-2*WALL, LENGTH-2*WALL,
                           RIM-FLOOR+1, 0.8)
    base = outer.cut(cavity)
    for px, py in PCB_HOLES:
        x, y = PCB_X+px, PCB_Y+py
        post = cylinder(POST_D, POST_HEIGHT+0.2, (x, y, FLOOR-0.2))
        base = base.fuse(post).cut(insert_socket(x, y, PCB_Z, PCB_INSERT_DEPTH))

    for x, y in COVER_POSTS:
        stem = cylinder(COVER_POST_STEM_D, RIM-FLOOR+0.2, (x, y, FLOOR-0.2))
        # Keep the stem clear of the PCB edge; widen the column only above it.
        shoulder_z = RIM-COVER_INSERT_DEPTH-2.0
        shoulder = cq.Solid.makeCone(
            COVER_POST_STEM_D/2, COVER_POST_D/2, 1.2, cq.Vector(x, y, shoulder_z),
        )
        cap = cylinder(COVER_POST_D, RIM-shoulder_z-1, (x, y, shoulder_z+1))
        if y < LENGTH/2:
            web = box(x-2, WALL-0.2, FLOOR-0.2, x+2, y, RIM)
        else:
            web = box(x-2, y, FLOOR-0.2, x+2, LENGTH-WALL+0.2, RIM)
        base = base.fuse(stem, web, shoulder, cap).cut(
            insert_socket(x, y, RIM, COVER_INSERT_DEPTH)
        )

    for _, py, jacket in LEFT_PORTS:
        y = PCB_Y+py
        base = base.cut(wall_port(jacket+CABLE_CLEARANCE, (0, y, CABLE_Z),
                                 (1, 0, 0), chamfer=EDGE_CHAMFER))
        # The tie runs through the raised bridge and around the jacket.
        bridge = box(4.0, y-2.3, FLOOR-0.15, 11.2, y+2.3, 10.0)
        slot = box(6.0, y-3, 5.5, 9.2, y+3, 8.15)
        base = base.fuse(bridge.cut(slot))

    for _, px, jacket in BOTTOM_PORTS:
        x = PCB_X+px
        wall_y = LENGTH-WALL
        base = base.cut(wall_port(jacket+CABLE_CLEARANCE, (x, wall_y, CABLE_Z),
                                 (0, 1, 0), chamfer=EDGE_CHAMFER))
        bridge = box(x-2.3, wall_y-6.3, FLOOR-0.15, x+2.3, wall_y-0.65, 10.0)
        slot = box(x-3, wall_y-4.95, 5.5, x+3, wall_y-1.95, 8.15)
        base = base.fuse(bridge.cut(slot))

    return base.cut(wall_port(DC_THREAD_OD+DC_CLEARANCE, (0, DC_Y, DC_Z), (1, 0, 0))).clean()


def engrave(shape, label, x, y, z, size, angle=0):
    marking = (cq.Workplane("XY").text(label, size, 0.65, font="Arial", combine=False)
               .val().rotate((0, 0, 0), (0, 0, 1), angle).translate((x, y, z)))
    return shape.cut(marking)


def cover_model():
    cover_top = RIM+LID_THICKNESS
    cover = rounded_plate(-OVERHANG, -OVERHANG, RIM, WIDTH+2*OVERHANG,
                          LENGTH+2*OVERHANG, LID_THICKNESS, 3.8)
    low = RIM-LIP_HEIGHT
    near = WALL+LIP_GAP
    lip_width = 1.5
    for x in (near, WIDTH-near-lip_width):
        cover = cover.fuse(box(x, 16, low, x+lip_width, LENGTH-16, RIM+0.1))
    for y in (near, LENGTH-near-lip_width):
        cover = cover.fuse(box(17, y, low, WIDTH-17, y+lip_width, RIM+0.1))

    for x, y in COVER_POSTS:
        cover = cover.cut(cylinder(3.3, LID_THICKNESS+2, (x, y, RIM-1)))
    face = cover_top-0.38
    cover = engrave(cover, "ATO V4.2", WIDTH/2, LENGTH/2, face, 7)
    cover = engrave(cover, "12V DC", 11, DC_Y, face, 3.2)
    for label, py, _ in LEFT_PORTS:
        cover = engrave(cover, label, 12, PCB_Y+py, face, 3.0)
    for label, px, _ in BOTTOM_PORTS:
        cover = engrave(cover, label, PCB_X+px, LENGTH-8.0, face, 2.7)
    return cover.clean()


def coupon_model():
    groups = [
        ("2 CORE", TWO_CORE_OD+CABLE_CLEARANCE, 0.3, EDGE_CHAMFER),
        ("3 CORE", THREE_CORE_OD+CABLE_CLEARANCE, 0.3, EDGE_CHAMFER),
        ("DC", DC_THREAD_OD+DC_CLEARANCE, 0.3, 0),
    ]
    coupon = box(0, 0, 0, 108, 28, 2.2).fuse(box(0, 4.8, 2.0, 108, 4.8+WALL, 15.5))
    for group, (label, nominal, step, chamfer) in enumerate(groups):
        for hole, offset in enumerate((-step, 0, step)):
            x = 6+group*36+hole*12
            d = round(nominal+offset, 2)
            coupon = coupon.cut(wall_port(d, (x, 4.8, 8.5), (0, 1, 0), chamfer=chamfer))
            coupon = engrave(coupon, f"{d:.1f}", x, 9.8, 1.87, 2.4)
        coupon = engrave(coupon, label, 18+group*36, 2.3, 1.87, 2.4)
    coupon = engrave(coupon, "M3", 6.5, 20.0, 1.87, 3.2)
    for x, offset in zip((25, 53, 81), (-0.1, 0, 0.1)):
        diameter = round(INSERT_BORE_D+offset, 2)
        post_top = 2.2+POST_HEIGHT
        post = cylinder(POST_D, POST_HEIGHT+0.2, (x, 19, 2.0))
        coupon = coupon.fuse(post).cut(
            insert_socket(x, 19, post_top, PCB_INSERT_DEPTH, diameter)
        )
        coupon = engrave(coupon, f"{diameter:.1f}", x, 25, 1.87, 2.7)
    return coupon.clean()


def board_model():
    board = box(PCB_X, PCB_Y, PCB_Z, PCB_X+PCB, PCB_Y+PCB, PCB_Z+PCB_THICKNESS)
    for px, py in PCB_HOLES:
        board = board.cut(cylinder(PCB_HOLE_D, PCB_THICKNESS+2, (PCB_X+px, PCB_Y+py, PCB_Z-1)))
    return board


def intersection_volume(shape, other):
    return sum(solid.Volume() for solid in shape.intersect(other).Solids())


def verify(base, cover, coupon):
    for name, model in (("base", base), ("cover", cover), ("coupon", coupon)):
        assert model.isValid() and len(model.Solids()) == 1, name
    board = board_model()
    checks = {
        "case_to_lid_mm3": intersection_volume(base, cover),
        "case_to_pcb_mm3": intersection_volume(base, board),
        "lid_to_pcb_mm3": intersection_volume(cover, board),
    }
    assert max(checks.values()) < 0.001, checks

    ports = [("DC", DC_THREAD_OD+DC_CLEARANCE, (0, DC_Y, DC_Z), (1, 0, 0))]
    ports.extend((label, jacket+CABLE_CLEARANCE, (0, PCB_Y+py, CABLE_Z), (1, 0, 0))
                 for label, py, jacket in LEFT_PORTS)
    ports.extend((label, jacket+CABLE_CLEARANCE, (PCB_X+px, LENGTH-WALL, CABLE_Z), (0, 1, 0))
                 for label, px, jacket in BOTTOM_PORTS)
    for name, diameter, point, axis in ports:
        core = cq.Vector(*point) + cq.Vector(*axis)*(WALL/2-0.1)
        undersize = cylinder(diameter-0.08, 0.2, core.toTuple(), axis)
        oversize = cylinder(diameter+0.08, 0.2, core.toTuple(), axis)
        assert intersection_volume(base, undersize) < 0.001, name
        assert intersection_volume(base, oversize) > 0.001, name

    pcb_centers = [(PCB_X+x, PCB_Y+y) for x, y in PCB_HOLES]
    insert_groups = (
        (pcb_centers, PCB_Z, PCB_INSERT_DEPTH, PCB_SCREW_LENGTH-PCB_THICKNESS),
        (COVER_POSTS, RIM, COVER_INSERT_DEPTH, COVER_SCREW_LENGTH-LID_THICKNESS),
    )
    assert (min(POST_D, COVER_POST_D)-INSERT_OUTER_D)/2 >= 1.6
    for centers, top, depth, screw_entry in insert_groups:
        assert INSERT_LENGTH+1 <= depth and depth-screw_entry > 0.5
        for x, y in centers:
            gauge = cylinder(INSERT_BORE_D-0.06, depth-0.2, (x, y, top-depth+0.1))
            oversize = cylinder(INSERT_BORE_D+0.06, 0.2, (x, y, top-1.25))
            bottom = cylinder(2.8, 0.15, (x, y, top-depth-0.2))
            assert intersection_volume(base, gauge) < 0.001, (x, y)
            assert intersection_volume(base, oversize) > 0.001, (x, y)
            assert intersection_volume(base, bottom) > 0.8, (x, y)
            screw = cylinder(3, screw_entry+4, (x, y, top-screw_entry))
            assert intersection_volume(base, screw) < 0.001, (x, y)
            assert intersection_volume(cover if top == RIM else board, screw) < 0.001, (x, y)
    checks["insert_bores_mm"] = {"diameter": INSERT_BORE_D, "pcb_depth": PCB_INSERT_DEPTH,
                                 "cover_depth": COVER_INSERT_DEPTH, "count": 8}
    checks["pcb_support_centers_mm"] = [[round(PCB_X+x, 2), round(PCB_Y+y, 2)] for x, y in PCB_HOLES]
    checks["port_centers_mm"] = {name: {"diameter": round(d, 2), "xyz": [round(v, 2) for v in point]}
                                for name, d, point, _ in ports}
    return checks


def export():
    base, cover, coupon = base_model(), cover_model(), coupon_model()
    checks = verify(base, cover, coupon)
    lid_for_print = (cover.rotate((0, 0, 0), (1, 0, 0), 180)
                     .translate((OVERHANG, LENGTH+OVERHANG, RIM+LID_THICKNESS)))
    shapes = [("ATO_V42_Base", base), ("ATO_V42_Lid_Print", lid_for_print),
              ("ATO_V42_Hole_Coupon", coupon)]
    for name, solid in shapes:
        solid.exportStl(str(OUTPUT/f"{name}.stl"), tolerance=0.02, angularTolerance=0.09)
    assembly = cq.Assembly(name="ATO_V42")
    assembly.add(base, name="Base", color=cq.Color(0.21, 0.30, 0.34))
    assembly.add(cover, name="Lid", color=cq.Color(0.67, 0.75, 0.76))
    assembly.export(str(OUTPUT/"ATO_V42_Enclosure.step"))
    checks["stl"] = {}
    for name, solid in shapes:
        bounds = solid.BoundingBox()
        checks["stl"][name] = {
            "dimensions_mm": [round(bounds.xlen, 2), round(bounds.ylen, 2), round(bounds.zlen, 2)],
            "volume_cm3": round(solid.Volume()/1000, 2),
        }
    print(json.dumps(checks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    export()
