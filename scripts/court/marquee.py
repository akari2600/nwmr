"""Palais-facing marquee. Coordinates in the leveled elevation run right and down."""
from math import cos, pi, radians, sin

from mathutils import Vector, geometry


def outline(start, *segments):
    """Straight vertices or cubic segments with two control points and an end."""
    points = [Vector(start)]
    for segment in segments:
        if len(segment) == 2:
            points.append(Vector(segment))
        else:
            a, b, c = map(Vector, segment)
            points.extend(geometry.interpolate_bezier(points[-1], a, b, c, 13)[1:-1])
            points.append(c)
    if points[-1] == points[0]:
        points.pop()
    return points


# Traced faces, including the narrow counters, the flared ends of C and the
# asymmetric U. The round letters overshoot the 107-unit cap height.
T = outline((0, 0), (82, 0), (82, 15), (55, 15), (55, 107), (27, 107),
            (27, 15), (0, 15))
H = outline((0, 0), (28, 0), (28, 42), (66, 42), (66, 0), (94, 0),
            (94, 107), (66, 107), (66, 58), (28, 58), (28, 107), (0, 107))
E = outline((0, 0), (64, 0), (64, 15), (28, 15), (28, 42), (61, 42),
            (61, 58), (28, 58), (28, 92), (65, 92), (65, 107), (0, 107))
F = outline((0, 0), (61, 0), (61, 15), (28, 15), (28, 43), (61, 43),
            (61, 59), (28, 59), (28, 107), (0, 107))
O = outline((58, -4), ((93, -4), (116, 19), (116, 53)),
            ((116, 87), (93, 111), (58, 111)), ((23, 111), (0, 88), (0, 54)),
            ((0, 20), (24, -4), (58, -4)))
O_IN = outline((58, 9), ((37, 9), (28, 29), (28, 53)),
               ((28, 78), (38, 98), (58, 98)), ((78, 98), (88, 79), (88, 54)),
               ((88, 29), (78, 9), (58, 9)))
D = outline((0, 0), (47, 0), ((82, 0), (101, 20), (101, 51)),
            ((101, 84), (80, 107), (46, 107)), (0, 107))
D_IN = outline((27, 12), (27, 95), (40, 95), ((62, 95), (73, 78), (73, 52)),
               ((73, 25), (62, 12), (42, 12)))
C = outline((94, 9), (89, 25), ((82, 16), (73, 10), (60, 10)),
            ((39, 10), (29, 29), (29, 54)), ((29, 82), (42, 98), (63, 98)),
            ((75, 98), (84, 93), (93, 85)), (91, 102),
            ((82, 108), (69, 111), (55, 111)), ((22, 111), (0, 89), (0, 55)),
            ((0, 20), (25, -4), (59, -4)), ((73, -4), (85, 0), (94, 9)))
U = outline((0, 0), (28, 0), (28, 65), ((28, 86), (37, 96), (54, 96)),
            ((71, 96), (79, 85), (79, 64)), (79, 0), (95, 0), (95, 64),
            ((95, 94), (78, 111), (48, 111)), ((15, 111), (0, 96), (0, 68)))
R = outline((0, 0), (40, 0), ((62, 0), (72, 10), (72, 27)),
            ((72, 41), (64, 50), (52, 54)), (85, 107), (54, 107),
            (27, 60), (27, 107), (0, 107))
R_IN = outline((27, 11), (27, 49), (30, 49), ((42, 49), (47, 42), (47, 29)),
               ((47, 17), (42, 11), (33, 11)))

LETTERS = [
    (230, T), (319, H), (430, E),
    (618, F), (689, O, O_IN), (812, O, O_IN), (940, D, D_IN),
    (1158, C), (1262, O, O_IN), (1389, U), (1498, R, R_IN), (1580, T),
]


def channel(mesh, material, point, left, *loops):
    # Clockwise in the drawing corresponds to +Y (back). Weld both caps to
    # the returns, including the inside walls of O, D and R.
    vertices = [p for loop in loops for p in loop]
    n = len(vertices)
    caps = geometry.tessellate_polygon(loops)
    faces = []
    for a, b, c in caps:
        if (vertices[b] - vertices[a]).cross(vertices[c] - vertices[a]) < 0:
            b, c = c, b
        faces.extend([(a, b, c), (n+c, n+b, n+a)])
    offset = 0
    for loop in loops:
        for i in range(len(loop)):
            a, b = offset+i, offset+(i+1) % len(loop)
            faces.append((b, a, a+n, b+n))
        offset += len(loop)
    mesh.poly(material, [point(left+x, 136+y, d) for d in (9, 34)
                         for x, y in vertices], faces)


# Third course breaking away from the grid, then the lower scattered squares.
# Each triple gives the center and clockwise angle in the leveled elevation.
LOOSE = [
    (244, 238, -22), (362, 257, 14), (696, 240, -21), (1045, 239, 4),
    (1202, 285, -19), (1340, 284, -21), (1435, 262, 14), (1516, 249, -31),
    (479, 302, 20), (654, 314, 14), (903, 305, -30), (1453, 343, -30),
    (1622, 305, 44), (474, 381, -11), (242, 437, -6), (611, 434, 2),
    (804, 433, -11), (1092, 412, -10), (1329, 411, 15), (1657, 432, 9),
]


def sweep(mesh, material, path, radius, sides=12):
    """Continuous round section through both hairpin bends, with closed ends."""
    points = list(map(Vector, path))
    vertices = []
    faces = [tuple(reversed(range(sides)))]
    for i, p in enumerate(points):
        tangent = (points[min(i+1, len(points)-1)] - points[max(i-1, 0)]).normalized()
        u = tangent.cross(Vector((0, 0, 1))).normalized()
        v = tangent.cross(u)
        for j in range(sides):
            a = 2*pi*j/sides
            vertices.append(p + radius*(cos(a)*u + sin(a)*v))
            if i:
                k = (i-1)*sides+j
                h = (i-1)*sides+(j+1) % sides
                faces.append((k, h, h+sides, k+sides))
    faces.append(tuple(range(len(vertices)-sides, len(vertices))))
    mesh.poly(material, vertices, faces)


def build_marquee(collection, Mesh, mat, center, lease_y, width, plaster, iron):
    # 1,710 units between jambs. The letter returns read as about a quarter
    # of cap height in the oblique views, the plaques only a few units thick.
    scale = width / 1710
    front = lease_y - .465
    top = 10.33 + 497*scale

    def point(x, y, depth=0):
        return (center + (x-945)*scale, front - depth*scale, top - y*scale)

    def finish(name, color, rough, metal=0):
        return mat('Marquee   /   '+name, color, metal, rough)

    panel = finish('warm white satin', 'f4eee5', .56)
    tiles = [finish('mist', 'd5d1df', .36), finish('lilac', 'bcb7d7', .34),
             finish('lavender', 'aaa0cb', .34), finish('violet', '8e82bd', .36)]
    edge = finish('plaque edges', '706577', .48)
    orange = finish('persimmon faces', 'ff8159', .34)
    returns = finish('painted returns', 'd65730', .39, .09)
    tube = finish('pale yellow tubing', 'f7e7a2', .22)

    case = Mesh(collection, 'Marquee • satin panel and recessed head')
    case.box(plaster, center, lease_y+.5, 13.65, width, 1, 6.64)
    case.box(iron, center, lease_y-.09, (top+16.62)/2, width, .18, 16.62-top)
    case.box(panel, center, (front+lease_y)/2, (top+10.33)/2, width-.14,
             lease_y-front, top-10.33)
    for side in (-1, 1):
        case.box(iron, center+side*(width-.07)/2, lease_y-.115, (top+10.33)/2,
                 .07, .23, top-10.33)
    case.emit(.012)

    squares = Mesh(collection, 'Marquee • lavender squares')

    def plaque(x, y, angle, color):
        a = radians(angle)
        corners = [point(x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a))
                   for u, v in [(-31.5,-31.5), (31.5,-31.5), (31.5,31.5), (-31.5,31.5)]]
        squares.prism(color, corners, (0, -3.5*scale, 0))

    for i in range(23):
        x = 227 + 65*i
        plaque(x, 97, 0, tiles[0])
        if i not in (9, 13, 19):
            plaque(x, 162, 0, tiles[1])
        if i in (4, 5, 11, 16, 21, 22):
            plaque(x, 227, 0, tiles[2])
    for x, y, angle in LOOSE:
        plaque(x, y, angle, tiles[2 if y < 265 else 3])
    relief = squares.emit(.009)
    plaques = relief.data
    plaques.materials.append(edge)
    relief.modifiers[0].material = len(plaques.materials)-1
    for face in plaques.polygons:
        if abs(face.normal.y) < .5:
            face.material_index = len(plaques.materials)-1

    letters = Mesh(collection, 'Marquee • THE FOOD COURT')
    for letter in LETTERS:
        channel(letters, returns, point, *letter)
    shells = letters.emit(.006).data
    shells.materials.append(orange)
    for face in shells.polygons:
        if face.normal.y < -.99:
            face.material_index = 1

    hardware = Mesh(collection, 'Marquee • pins and tube supports')
    for x in (271, 333, 399, 444, 632, 703, 791, 826, 914, 954, 1027,
              1172, 1276, 1364, 1403, 1476, 1512, 1621):
        for y in (177, 216):
            hardware.cyl(iron, point(x, y), point(x, y, 9), scale*3, 8)
    hardware.box(panel, *point(140, 455, 4), 15*scale, 8*scale, 23*scale)
    hardware.box(panel, *point(140, 457, 10), 11*scale, 4*scale, 12*scale)

    # One wave in two lengths with turned-back ends. The second line seen
    # from below is its shadow, offset by the clips holding it off the wall.
    def wave(x, depth=14):
        return point(x, 337 - 51*sin((x-945)*pi/765), depth)

    glass = Mesh(collection, 'Marquee • swept tube')
    for left, right in [(204, 936), (954, 1687)]:
        points = [wave(left+(right-left)*i/48) for i in range(49)]
        for x, direction in [(left, 1), (right, -1)]:
            foot = x + direction*14
            hardware.cyl(iron, wave(foot, 0), wave(foot, 4), 5*scale, 12)
            bend = [wave(x-direction*5*sin(i*pi/8), 9+5*cos(i*pi/8)) for i in range(1, 9)]
            bend.append(wave(foot, 4))
            if x == left:
                points[:0] = reversed(bend)
            else:
                points.extend(bend)
        sweep(glass, tube, points, 2*scale)
    for x in (251, 405, 553, 731, 893, 997, 1168, 1286, 1486, 1649):
        hardware.cyl(iron, wave(x, 0), wave(x, 3), 3.8*scale, 10)
        hardware.cyl(iron, wave(x, 3), wave(x, 14), 1.3*scale, 8)
        hardware.cyl(iron, wave(x-1), wave(x+1), 2.7*scale, 12)
    hardware.emit()
    for face in glass.emit().data.polygons:
        face.use_smooth = len(face.vertices) == 4
