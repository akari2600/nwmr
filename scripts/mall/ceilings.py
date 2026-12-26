"""Photogrammetrically calibrated concourse, court, and entrance passage ceilings.

Reconstructs the stepped ceilings, clerestories, splayed skylight shafts, suspended
pendant lattices, perimeter indirect coves, column uplight sconces, Macy's Arcade
clock, and Entrance D corridor/portal from plans/survey/ceilings.csv.
"""


def build_concourse_ceilings():
 c = new('Galleries   /   calibrated ceilings, skylights & fixtures', street)
 l = new('Galleries   /   ceiling & skylight fills', c)

 joint = mat('Gallery   /   enamel spline', 'b7ad9e', .06, .55)
 terracotta = mat('Hall   /   sconce bracket terracotta', 'a54e2e', .32, .38)
 frosted = glow('Hall   /   frosted sconce glass', 'fff1d6', 2.4)
 lattice_sage = mat('Hall   /   pendant lattice sage', '56746c', .25, .42)
 cove_glow = glow('Hall   /   indirect cove strip', 'ffe8c4', 4.2)
 brick_d = mat('Entrance D   /   buff wall brick', 'b59e83', 0, .80, ('d0bfa6', 2.2))
 floor_d = mat('Entrance D   /   quarry brick floor', '87543e', .04, .44, ('a26d53', 3.4))
 clock_face = mat('Arcade   /   clock dial white', 'f4efe4', 0, .35)
 red_door = mat('Entrance D   /   red service door', '8c2520', .15, .42)
 precast = M('Buff precast')
 silvercap = M('Silver caps')

 def acoustic_bank(n, x0, x1, y0, y1, z, ys, area_fill=True):
  obj = Mesh(c, n)
  obj.rect(cream, x0, x1, y0, y1, z, z + .35)
  for x in np.arange(x0, x1 - .02, 2):
   obj.box(joint, x, (y0 + y1) / 2, z - .012, .023, y1 - y0, .026)
  for y in np.arange(y0, y1 - .02, 2):
   obj.box(joint, (x0 + x1) / 2, y, z - .013, x1 - x0, .024, .026)
  nx = max(1, round((x1 - x0) / 7.25))
  step = (x1 - x0) / nx
  for i in range(nx):
   x = x0 + step * (.5 + i)
   for j, y in enumerate(ys):
    down(obj, x, y, z, .272)
    if i % 3 == 0 and (j % 2 == 1 or len(ys) == 1):
     u = x + .41 * step
     if u + .9 < x1:
      obj.box(cream, u, y, z - .044, 1.71, 1.71, .08)
      for r in range(5):
       ring(obj, joint, u, y, z - .095, 1.63 - .267 * r, 1.63 - .267 * r, .034, .055)
    if i % 4 == 3 and not j % 2:
     tube(obj, metal, (x - 1.58, y, z - .172), (x - 1.58, y, z), .034)
     tube(obj, iron, (x - 1.58, y, z - .19), (x - 1.58, y, z - .15), .071)
  if area_fill:
   count = max(1, round((x1 - x0) / 14.5))
   span = (x1 - x0) / count
   dep = y1 - y0
   for i in range(count):
    u = x0 + span * (i + .5)
    ny = max(1, round(dep / 15.8))
    for j in range(ny):
     v = y0 + (j + .5) * dep / ny
     light(l, n + '   /   lamps', (u, v, z - .22), 1.37 * span * dep / ny, .8 * span, (1, .824, .633), (u, v, .02), .76 * dep / ny)
  obj.emit()['Basis'] = 'Photogrammetrically calibrated acoustic ceiling zone.'

 def splayed_shaft(obj, bx0, bx1, by0, by1, zb, tx0, tx1, ty0, ty1, zt, thick=.38):
  # Four solid tapered drywall walls closing a splayed skylight shaft cleanly flush with the ceiling opening.
  zb0 = zb + .005
  obj.prism(cream, [(bx0, by0, zb0), (bx1, by0, zb0), (tx1, ty0, zt), (tx0, ty0, zt)], (0, -thick, 0))
  obj.prism(cream, [(bx0, by1, zb0), (bx1, by1, zb0), (tx1, ty1, zt), (tx0, ty1, zt)], (0, thick, 0))
  obj.prism(cream, [(bx0, by0 - thick, zb0), (bx0, by1 + thick, zb0), (tx0, ty1 + thick, zt), (tx0, ty0 - thick, zt)], (-thick, 0, 0))
  obj.prism(cream, [(bx1, by0 - thick, zb0), (bx1, by1 + thick, zb0), (tx1, ty1 + thick, zt), (tx1, ty0 - thick, zt)], (thick, 0, 0))

 def sconce(obj, x, y, dir_y, col_hw=1.0):
  # Iconic Northwest Mall terracotta vertical pole + triangular bracket + conical frosted uplight bowl.
  yp = y + dir_y * (col_hw + .08)
  yb = yp + dir_y * 1.55
  obj.box(terracotta, x, yp, 4.70, .13, .13, 8.30)
  for zc in (1.2, 4.5, 8.2):
   obj.box(iron, x, y + dir_y * (col_hw + .03), zc, .22, .12, .14)
  obj.bar(terracotta, (x, yp, 8.78), (x, yb, 8.78), .11, .11, (1, 0, 0))
  obj.bar(terracotta, (x, yp, 7.20), (x, yb, 8.78), .10, .10, (1, 0, 0))
  obj.bar(terracotta, (x, yp, 8.10), (x, yp + dir_y * .78, 8.78), .07, .07, (1, 0, 0))
  lathe(obj, terracotta, x, yb, [(8.68, .08), (8.82, .18), (8.94, .22)], 16)
  lathe(obj, frosted, x, yb, [(8.88, .18), (9.08, .44), (9.35, .74), (9.48, .86), (9.50, .81), (9.02, .26)], 24)
  tube(obj, halogen, (x, yb, 9.15), (x, yb, 9.36), .20, 12)

 def pendant_lattice(obj, x0, x1, y0, y1, z_grid, z_ceil, z_bulb, pitch=3.6, drop_step=2):
  # Suspended sage-green tubular metal light grid with vertical drop-cord filament globes.
  ring(obj, lattice_sage, (x0 + x1) / 2, (y0 + y1) / 2, z_grid, x1 - x0, y1 - y0, .18, .14)
  nx = max(2, round((x1 - x0) / pitch))
  ny = max(2, round((y1 - y0) / pitch))
  xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
  ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
  for x in xs[1:-1]:
   obj.box(lattice_sage, x, (y0 + y1) / 2, z_grid, .075, y1 - y0, .13)
  for y in ys[1:-1]:
   obj.box(lattice_sage, (x0 + x1) / 2, y, z_grid, x1 - x0, .075, .13)
  for i in range(0, nx + 1, max(2, nx // 4)):
   for j in range(0, ny + 1, max(2, ny // 3)):
    tube(obj, iron, (xs[i], ys[j], z_grid + .06), (xs[i], ys[j], z_ceil), .028, 6)
  for i in range(1, nx, drop_step):
   for j in range(1, ny, drop_step):
    px, py = xs[i], ys[j]
    tube(obj, iron, (px, py, z_bulb + .28), (px, py, z_grid - .04), .024, 6)
    tube(obj, brass, (px, py, z_bulb + .22), (px, py, z_bulb + .34), .07, 10)
    lathe(obj, halogen, px, py, [(z_bulb - .16, .01), (z_bulb - .12, .12), (z_bulb, .18), (z_bulb + .14, .14), (z_bulb + .22, .06)], 12)

 # =========================================================================
 # 1. WEST COURT 2 CLERESTORY HALL (X = -160..-80, Y = -15.875..+45.0)
 # =========================================================================
 acoustic_bank('West Court 2   /   south side aisle soffit', -160.0, -80.0, -16.2, -4.0, 10.41, [-10.0])
 acoustic_bank('West Court 2   /   north side aisle soffit', -160.0, -80.0, 34.0, 45.5, 10.41, [39.5])

 wc2 = Mesh(c, 'West Court 2   /   clerestory hall, colonnade & pendant grid')
 # High smooth painted plaster ceiling at Z = 20.25 ft + 5 transverse N-S ceiling beams
 wc2.rect(cream, -160.4, -79.6, -4.4, 34.4, 20.25, 20.60)
 for bx in (-160.0, -140.0, -120.0, -100.0, -80.0):
  wc2.box(cream, bx, 15.0, 19.85, 1.4, 38.4, .82)
 # East (X=-80) and West (X=-160) stepped end bulkheads closing Z = 10.41..20.30
 for ex in (-160.0, -80.0):
  wc2.rect(cream, ex - .35, ex + .35, -4.4, 34.4, 10.41, 20.30)
  wc2.box(pale, ex, 15.0, 10.50, .82, 38.4, .20)
 # North (Y=+34.0) and South (Y=-4.0) colonnade columns, upper fascia & clerestory trim
 for sy, y_col, y_fasc, dir_y in [(-1, -5.0, -4.15, 1), (1, 35.0, 34.15, -1)]:
  # Upper cream fascia band Z = 10.41..15.55 + upper header Z = 19.25..20.30
  wc2.rect(cream, -160.2, -79.8, y_fasc - .35, y_fasc + .35, 10.41, 15.55)
  wc2.rect(cream, -160.2, -79.8, y_fasc - .35, y_fasc + .35, 19.25, 20.30)
  wc2.box(pale, -120.0, y_fasc, 10.48, 80.2, .78, .18)
  wc2.box(darkmetal, -120.0, y_fasc, 15.52, 80.0, .62, .16)
  wc2.box(darkmetal, -120.0, y_fasc, 19.28, 80.0, .62, .16)
  # 5 square colonnade columns (X = -160..-80, Y = -5 & +35) with sage trim & uplight sconces
  for bx in (-160.0, -140.0, -120.0, -100.0, -80.0):
   wc2.box(cream, bx, y_col, 5.22, 2.0, 2.0, 10.44)
   wc2.box(iron, bx, y_col, .28, 2.06, 2.06, .56)
   wc2.box(border, bx, y_col, 2.85, 2.08, 2.08, .32)
   wc2.box(border, bx, y_col, 8.48, 2.08, 2.08, .32)
   wc2.box(pale, bx, y_col, 10.28, 2.18, 2.18, .28)
   # Upper pilaster continuing through the clerestory zone
   wc2.box(cream, bx, y_fasc, 17.40, 1.90, .82, 3.88)
   if -155 < bx < -85:
    sconce(wc2, bx, y_col, dir_y, col_hw=1.0)
  # Recessed dark rectangular HVAC return grilles centered in each 20-ft bay fascia
  for gx in (-150.0, -130.0, -110.0, -90.0):
   gy = y_fasc + dir_y * .36
   wc2.box(iron, gx, gy, 13.30, 5.2, .08, 1.65)
   for lv in range(7):
    wc2.box(metal, gx, gy + dir_y * .04, 12.62 + lv * .22, 4.95, .07, .05)
 # Four bays of suspended sage-green tubular metal light lattice at Z = 18.50 + drop bulbs at 16.00
 for bay in range(4):
  x0 = -158.4 + bay * 20.0
  x1 = -141.6 + bay * 20.0
  pendant_lattice(wc2, x0, x1, -1.8, 31.8, 18.50, 20.25, 16.00, pitch=3.8, drop_step=2)
  light(l, 'West Court 2   /   clerestory bay fill', ((x0 + x1) / 2, 15.0, 16.4), 560, 16.0, (.96, .93, .88), ((x0 + x1) / 2, 15.0, 0.0), 22.0)
 wc2.emit(.012)['Basis'] = 'Photo 113/116/130 photogrammetric fit (20.25 ft ceiling, 15.5-19.3 ft N/S clerestories).'

 # Teal arched "North Wing" directional sign mounted on west bulkhead (X = -159.55, facing East)
 nw_pr = group(c, 'West Court 2   /   North Wing sign', (-159.55, 15.0, 11.45), 90)
 nws = Mesh(c, 'West Court 2   /   North Wing sign board', nw_pr)
 nws.box(slate, 0, -.12, 1.25, 9.6, .22, 2.50)
 nws.box(teal, 0, -.24, 1.26, 9.3, .08, 2.30)
 for off, rr, mm in [(-.20, 2.65, brown), (-.29, 2.50, jade)]:
  nws.prism(mm, [(rr * cos(pi * j / 32), off, 2.58 + 1.55 * rr / 2.65 * sin(pi * j / 32)) for j in range(33)], (0, .12, 0))
 nws.box(metal, 0, -.18, 2.62, 9.2, .24, .18)
 nws.box(brown, 0, -.18, 2.78, 8.8, .15, .08)
 nw_labels = [['Antique Center', 'Old Navy', ''], ['Entrance C', 'Entrance D', '']]
 for side in (-1, 1):
  for row, txt in enumerate(nw_labels[int(side == 1)]):
   xx = side * 2.15
   zz = 1.94 - .68 * row
   nws.box(black, xx, -.30, zz, 3.55, .06, .52)
   if txt:
    tlabel(c, txt, (xx, -.35, zz), min(3.2, .25 * len(txt)), .29, white, 'Arial Bold', dep=.02, pr=nw_pr)
   else:
    for dz, ww in [(-.05, 1.85), (.06, 2.25)]:
     nws.box(pale, xx, -.34, zz + dz, ww, .025, .04)
 nws.emit(.03)
 tlabel(c, 'North', (0, -.36, 3.45), 2.1, .46, black, 'Arial Bold', dep=.03, pr=nw_pr)
 tlabel(c, 'W  I  N  G', (0, -.36, 2.95), 1.4, .16, brown, 'Arial Bold', dep=.02, pr=nw_pr)

 # =========================================================================
 # 2. WEST GALLERY C-JUNCTION (X = -189.25..-160.0, Y = -15.875..+45.5)
 # =========================================================================
 acoustic_bank('West   /   C junction', -189.25, -160.0, -15.9, 45.4, 10.41, [-10, -2, 6, 14, 22, 30, 38])

 # =========================================================================
 # 3. WEST GALLERY WITH TWO SPLAYED SKYLIGHT WELLS (X = -349.5..-189.25)
 # =========================================================================
 wg = Mesh(c, 'West Gallery   /   14.25 ft smooth ceiling & twin skylight wells')
 z_wg = 14.25
 roof(wg, cream, -349.75, -189.1, -15.65, 15.55, z_wg + .35, [(-324.0, -302.0, -4.0, 4.0), (-264.0, -240.0, -4.0, 4.0)], th=.35)
 # Upper cream drywall fascia closing storefront walls from Z = 10.375..14.35
 wg.rect(cream, -349.75, -189.1, -15.75, -15.32, 10.35, z_wg + .35)
 wg.rect(cream, -349.75, -189.1, 15.20, 15.65, 10.35, z_wg + .35)
 # East step bulkhead down to 10.41 ft C-junction
 wg.rect(cream, -189.55, -189.05, -15.65, 15.55, 10.41, z_wg + .35)
 wg.box(pale, -189.25, -.05, 10.48, .56, 30.8, .18)
 # Subtle wall pilasters along north and south storefronts (clear of West lane Y=-13.05..-8.05)
 for px in range(-340, -195, 20):
  for py in (-15.18, 15.05):
   wg.box(cream, px, py, z_wg / 2, .75, .36, z_wg)
   wg.box(border, px, py, 2.85, .80, .40, .28)
   wg.box(border, px, py, 8.48, .80, .40, .28)
 # Twin splayed drywall skylight shafts up to the open roof curbs at Z = 25.60
 splayed_shaft(wg, -324.0, -302.0, -4.0, 4.0, z_wg, -323.0, -303.0, -2.2, 2.2, 25.62)
 splayed_shaft(wg, -264.0, -240.0, -4.0, 4.0, z_wg, -263.0, -241.0, -2.2, 2.2, 25.62)
 # Twin rows of recessed round downlights (Y = +/-9.5) and centered HVAC diffusers
 for j, x in enumerate(np.arange(-344.0, -193.0, 9.5)):
  for y in (-9.6, 9.6):
   down(wg, x, y, z_wg, .30, halogen)
  if j % 2 == 0 and not (-325 < x < -301 or -265 < x < -239):
   wg.box(cream, x, 0.0, z_wg - .04, 1.75, 1.75, .08)
   for r in range(5):
    ring(wg, joint, x, 0.0, z_wg - .09, 1.65 - .27 * r, 1.65 - .27 * r, .032, .055)
  if j % 2 == 0:
   light(l, 'West Gallery   /   downlight fill', (x, 0.0, z_wg - .25), 240, 14.0, (1, .84, .66), (x, 0.0, 0.0), 18.0)
 for wx in (-313.0, -252.0):
  light(l, 'West Gallery   /   skylight well daylight', (wx, 0.0, 23.5), 1150, 18.0, (.80, .90, 1.0), (wx, 0.0, 0.0), 4.0)
 wg.emit()['Basis'] = 'Photos 028/126 photogrammetric fit (14.25 ft smooth ceiling + 2 splayed wells).'

 # =========================================================================
 # 4. WEST COURT 4 FOUNTAIN HALL (X = -400.75..-349.5, Y = -26.625..+27.125)
 # =========================================================================
 wc4 = Mesh(c, 'West Court 4   /   18.00 ft cove ceiling & splayed fountain skylight')
 z_c4, z_cove = 18.00, 15.75
 roof(wc4, cream, -400.95, -349.35, -26.85, 27.35, z_c4 + .35, [(-384.0, -368.0, -4.0, 12.0)], th=.35)
 # Outer upper perimeter walls closing Z = 10.375..18.35 cleanly on all 4 sides
 wc4.rect(cream, -401.1, -400.55, -26.85, 27.35, 10.35, z_c4 + .35)
 wc4.rect(cream, -400.95, -349.35, -26.95, -26.45, 10.35, z_c4 + .35)
 # North wall above Entrance D opening (-400.75..-383.625 @ 10.60) and Units 456/454 (-383.625..-349.5 @ 10.375)
 wc4.rect(cream, -400.95, -383.4, 26.95, 27.45, 10.60, z_c4 + .35)
 wc4.rect(cream, -383.65, -349.35, 26.95, 27.45, 10.35, z_c4 + .35)
 # East bulkhead wall facing West Court 4 above West Gallery (14.25..18.35) + flanking returns (-26.6..-15.4 & 15.2..27.1)
 wc4.rect(cream, -349.75, -349.25, -15.5, 15.4, z_wg, z_c4 + .35)
 wc4.rect(cream, -349.75, -349.25, -26.85, -15.35, 10.35, z_c4 + .35)
 wc4.rect(cream, -349.75, -349.25, 15.20, 27.35, 10.35, z_c4 + .35)
 # Continuous 4-sided recessed indirect perimeter light cove (west edge at -397.4 cleanly clears JCPenney precast piers)
 xw_cove, xe_cove, ys_cove, yn_cove = -397.4, -351.7, -24.4, 24.9
 cx4, cy4 = (xw_cove + xe_cove) / 2, (ys_cove + yn_cove) / 2
 cw4, cd4 = xe_cove - xw_cove, yn_cove - ys_cove
 ring(wc4, cream, cx4, cy4, z_cove + .42, cw4, cd4, .86, .36)
 ring(wc4, pale, cx4, cy4, z_cove - .02, cw4 + .2, cd4 + .2, .14, .46)
 # Horizontal soffit shelf connecting outer perimeter walls to the dropped cove lip (Z = 15.75)
 roof(wc4, cream, -400.9, -349.4, -26.8, 27.3, z_cove + .20, [(xw_cove, xe_cove, ys_cove, yn_cove)], th=.22)
 # Hidden warm luminous cove strip tucked inside the 15.95..18.00 indirect trough
 ring(wc4, cove_glow, cx4, cy4, z_cove + .48, cw4 + .8, cd4 + .8, .22, .16)
 for (lx, ly, tx, ty, sw) in [
  (cx4, ys_cove - 1.0, cx4, -14.0, 44.0),
  (cx4, yn_cove + 1.0, cx4, 14.0, 44.0),
  (xw_cove - 1.0, cy4, -386.0, cy4, 46.0),
  (xe_cove + 1.0, cy4, -362.0, cy4, 46.0),
 ]:
  light(l, 'West Court 4   /   perimeter cove wash', (lx, ly, z_cove + .85), 420, sw, (1, .88, .70), (tx, ty, z_c4 + 1.5), 1.4)
 # Centered splayed 2-panel skylight shaft rising to 10x10 ft curb at Z = 25.65
 splayed_shaft(wc4, -384.0, -368.0, -4.0, 12.0, z_c4, -381.0, -371.0, -1.0, 9.0, 25.68)
 # Central divider structural mullion across the 2-panel fountain skylight (Photo 077/178)
 wc4.box(cream, -376.0, 4.0, 25.35, .52, 10.4, .68)
 wc4.box(darkmetal, -376.0, 4.0, 25.00, .56, 10.4, .12)
 light(l, 'West Court 4   /   skylight daylight', (-376.0, 4.0, 24.4), 1600, 9.5, (.80, .90, 1.0), (-376.0, 4.0, 0.0), 9.5)
 # Recessed downlights & corner HVAC diffusers in the 18.00 ft ceiling
 for x in (-393.0, -376.0, -358.0):
  for y in (-18.0, 4.0, 19.5):
   if -385 < x < -367 and -5 < y < 13:
    continue
   down(wc4, x, y, z_c4, .34, halogen)
 for x in (-392.0, -358.0):
  for y in (-14.0, 18.0):
   wc4.box(cream, x, y, z_c4 - .04, 1.85, 1.85, .08)
   for r in range(5):
    ring(wc4, joint, x, y, z_c4 - .09, 1.72 - .28 * r, 1.72 - .28 * r, .034, .055)
 wc4.emit()['Basis'] = 'Photos 077/178 photogrammetric fit (18.00 ft ceiling, 15.75 ft cove lip, 2-panel skylight).'

 # =========================================================================
 # 5. ENTRANCE D CORRIDOR & PORTAL (X = -400.75..-379.5, Y = 27.125..180.38)
 # =========================================================================
 ed = Mesh(c, 'Entrance D   /   corridor ceiling, quarry floor, brick piers & portal')
 z_d = 10.60
 # Warm terracotta running-bond quarry-brick floor slab (Photo 033/034)
 ed.rect(floor_d, -400.75, -383.625, 27.125, 49.75, -.016, .004)
 ed.rect(floor_d, -400.75, -379.50, 49.75, 180.50, -.016, .004)
 ed.rect(floor_d, -379.50, -368.625, 146.50, 154.375, -.016, .004)
 # 10.60 ft 2x2 acoustic-tile ceiling
 for x0, x1, y0, y1 in [(-400.9, -383.4, 27.1, 49.85), (-400.9, -379.3, 49.75, 181.2), (-379.5, -368.5, 146.4, 154.5)]:
  ed.rect(cream, x0, x1, y0, y1, z_d, z_d + .32)
  for x in np.arange(x0, x1 - .02, 2.0):
   ed.box(joint, x, (y0 + y1) / 2, z_d - .012, .022, y1 - y0, .024)
  for y in np.arange(y0, y1 - .02, 2.0):
   ed.box(joint, (x0 + x1) / 2, y, z_d - .012, x1 - x0, .022, .024)
 # West buff-brick wall facing & vertical brick pilasters aligned directly with JCPenney's 21.75 ft structural bays
 ed.rect(brick_d, -400.75, -400.32, 27.125, 180.25, 0.0, z_d)
 for py in [39.0, 60.75, 82.5, 104.25, 126.0, 147.75, 169.5]:
  ed.rect(brick_d, -400.75, -397.95, py - 1.95, py + 1.95, 0.0, z_d)
  ed.box(iron, -400.28, py - 10.875, z_d / 2, .08, .08, z_d)
 # East clean drywall trim, dark ceiling reveal channel, recessed south niches & red utility door (Photo 033/034)
 ed.box(darkmetal, -383.72, 38.44, z_d - .22, .22, 22.6, .42)
 ed.box(darkmetal, -379.62, 115.0, z_d - .22, .22, 130.5, .42)
 ed.box(iron, -383.70, 38.44, .22, .12, 22.6, .44)
 ed.box(iron, -379.60, 115.0, .22, .12, 130.5, .44)
 for ny in (33.5, 42.5):
  ed.box(pale, -383.72, ny, 4.8, .16, 4.4, 6.2)
  ed.box(rear, -383.68, ny, 4.8, .10, 3.8, 5.6)
 ed.box(red_door, -379.72, 160.0, 3.55, .14, 3.2, 7.1)
 ed.box(chrome, -379.82, 158.75, 3.35, .12, .14, .42)
 # Centerline 2x4 luminous fluorescent troffers + twin rows of recessed round downlights + south return grille
 ed.box(iron, -394.0, 34.5, z_d - .03, 4.0, 4.0, .06)
 for i in range(2):
  for j in range(2):
   ring(ed, darkmetal, -395.0 + i * 2.0, 33.5 + j * 2.0, z_d - .06, 1.9, 1.9, .05, .08)
 for ty in range(40, 172, 20):
  tx = -391.2 if ty < 52 else -389.6
  ed.box(silver, tx, ty, z_d - .025, 2.04, 4.04, .06)
  ed.box(soft, tx, ty, z_d - .048, 1.88, 3.88, .04)
  light(l, 'Entrance D   /   troffer fill', (tx, ty, z_d - .22), 265, 5.5, (.98, .95, .90), (tx, ty, 0.0), 10.0)
 for dy in range(32, 174, 12):
  for dx in (-395.6, -385.2 if dy < 50 else -383.8):
   down(ed, dx, dy, z_d, .26, halogen)
 # Recessed dark-bronze glass Entrance D Portal at W282 (X = -395.875..-384.0, Y = 174.125)
 dx0, dx1, dy_door = -395.875, -384.0, 174.125
 dw = dx1 - dx0
 rail_d = 7.05
 for i in range(5):
  fx = dx0 + dw * i / 4
  ed.box(darkmetal, fx, dy_door, z_d / 2, .18, .34, z_d)
 ed.box(darkmetal, (dx0 + dx1) / 2, dy_door, rail_d, dw, .36, .22)
 ed.box(darkmetal, (dx0 + dx1) / 2, dy_door, z_d - .08, dw, .36, .18)
 ed.box(nickel, (dx0 + dx1) / 2, dy_door, .03, dw, .68, .06)
 for i in range(4):
  la = dx0 + dw * i / 4 + .09
  lb = dx0 + dw * (i + 1) / 4 - .09
  lm = (la + lb) / 2
  # Door leaf frame + clear glass + transom clear glass
  ed.box(darkmetal, lm, dy_door, .22, lb - la, .18, .44)
  ed.box(darkmetal, lm, dy_door, rail_d - .18, lb - la, .18, .20)
  ed.poly(glass, [(la, dy_door, .44), (lb, dy_door, .44), (lb, dy_door, rail_d - .28), (la, dy_door, rail_d - .28)])
  ed.poly(glass, [(la, dy_door, rail_d + .11), (lb, dy_door, rail_d + .11), (lb, dy_door, z_d - .17), (la, dy_door, z_d - .17)])
  tube(ed, darkmetal, (la + .20, dy_door - .22, 3.30), (lb - .20, dy_door - .22, 3.30), .045, 10)
  tube(ed, darkmetal, (la + .20, dy_door + .22, 3.30), (lb - .20, dy_door + .22, 3.30), .045, 10)
 # Exterior buff-precast header closing Entrance D's exterior opening above Z = 10.60..20.14
 ed.rect(precast, -396.1, -383.8, 180.5, 181.5, z_d, 20.0)
 ed.rect(silvercap, -396.2, -383.7, 180.42, 181.58, 20.0, 20.29)
 ed.emit(.012)['Basis'] = 'Photos 033/034/178 Entrance D corridor (10.60 ft acoustic ceiling, brick floor & W282 portal).'
 for cx_lbl in (-391.42, -388.45):
  tlabel(c, 'ENTRANCE', (cx_lbl, dy_door + .06, 9.48), 2.15, .36, decal, 'Arial Bold', ang=180, dep=.01)
  tlabel(c, 'D', (cx_lbl, dy_door + .06, 8.30), .96, 1.24, decal, 'Arial Bold', ang=180, dep=.012)

 # =========================================================================
 # 6. EAST COURT 6 HIGH SKYLIGHT HALL (X = 110.0..160.5)
 # =========================================================================
 ec6 = Mesh(c, 'East Court 6   /   16.25 ft skylight hall, stepped bulkheads & pendant grid')
 z_e6 = 16.25
 # High smooth painted plaster ceiling with north & south longitudinal strip skylight cutouts
 # West lobe X = 110.0..120.625 spans Y = -0.50..+29.75; East lobe X = 120.625..160.5 spans Y = -15.375..+29.75
 roof(ec6, cream, 109.8, 120.65, -.70, 29.95, z_e6 + .35, [(111.5, 120.65, 23.6, 29.2)], th=.35)
 roof(ec6, cream, 120.65, 160.7, -15.60, 29.95, z_e6 + .35, [(120.65, 159.0, 23.6, 29.2), (121.5, 159.0, -14.8, -9.2)], th=.35)
 # Signature two-tier stepped bulkheads at West (X = 110.0) and East (X = 160.5) ends (Photo 155/158)
 # West end (X = 110.0, Y = -0.5..+29.75)
 ec6.rect(cream, 109.4, 110.15, -.70, 29.95, 10.37, 12.60)
 ec6.rect(cream, 109.0, 109.55, -.70, 29.95, 12.50, z_e6 + .35)
 ec6.rect(cream, 109.0, 110.15, -.70, 29.95, 12.48, 12.72)
 ec6.box(pale, 110.05, 14.62, 10.44, .32, 30.4, .16)
 # East end (X = 160.5, Y = -15.375..+15.625 open gallery + 15.625..29.75 Unit 246 return)
 ec6.rect(cream, 160.35, 161.10, -15.60, 15.85, 10.37, 12.60)
 ec6.rect(cream, 160.95, 161.50, -15.60, 15.85, 12.50, z_e6 + .35)
 ec6.rect(cream, 160.35, 161.50, -15.60, 15.85, 12.48, 12.72)
 ec6.box(pale, 160.45, .12, 10.44, .32, 31.2, .16)
 # Upper cream drywall closures on all perimeter storefront walls (10.375..16.35)
 ec6.rect(cream, 109.8, 160.7, 29.60, 30.10, 10.35, z_e6 + .35)
 ec6.rect(cream, 109.8, 120.8, -.80, -.35, 10.35, z_e6 + .35)
 ec6.rect(cream, 120.4, 120.85, -15.60, -.35, 10.35, z_e6 + .35)
 ec6.rect(cream, 120.4, 160.7, -15.75, -15.25, 10.35, z_e6 + .35)
 ec6.rect(cream, 160.35, 160.95, 15.55, 29.95, 10.35, z_e6 + .35)
 # Twin splayed strip skylight shafts rising from 16.25 ft ceiling up to open roof curbs at Z = 25.00
 splayed_shaft(ec6, 111.5, 159.0, 23.6, 29.2, z_e6, 112.0, 158.5, 24.4, 28.4, 25.02)
 splayed_shaft(ec6, 121.5, 159.0, -14.8, -9.2, z_e6, 122.0, 158.5, -14.0, -10.0, 25.02)
 light(l, 'East Court 6   /   north strip skylight', (135.25, 26.4, 24.0), 1550, 44.0, (.80, .90, 1.0), (135.25, 22.0, 0.0), 4.0)
 light(l, 'East Court 6   /   south strip skylight', (140.25, -12.0, 24.0), 1350, 34.0, (.80, .90, 1.0), (140.25, -8.0, 0.0), 4.0)
 # Suspended sage-green tubular metal light lattice at Z = 14.80 ft with drop bulbs at Z = 12.60 ft
 pendant_lattice(ec6, 113.0, 157.5, 2.0, 21.0, 14.80, z_e6, 12.60, pitch=3.7, drop_step=2)
 pendant_lattice(ec6, 124.0, 157.5, -7.2, 2.0, 14.80, z_e6, 12.60, pitch=3.7, drop_step=2)
 for x in (122.0, 136.0, 150.0):
  for y in (1.5, 15.0):
   down(ec6, x, y, z_e6, .30, halogen)
  light(l, 'East Court 6   /   pendant fill', (x, 8.0, 13.0), 340, 14.0, (1, .84, .66), (x, 8.0, 0.0), 18.0)
 ec6.emit(.012)['Basis'] = 'Photos 062/132/155/158 photogrammetric fit (16.25 ft ceiling, twin strip skylights, pendant grid).'

 # =========================================================================
 # 7. EAST GALLERY EAST BRIDGE (X = 160.5..242.0, Y = -15.57..+15.88)
 # =========================================================================
 acoustic_bank('East   /   west of B', 160.5, 242.0, -15.57, 15.88, 10.37, [-11, -3, 5, 12])

 # =========================================================================
 # 8. MACY'S ARCADE SIDE AISLES, COLUMN SCONCES, GRILLES & CLOCK (X = 242..401)
 # =========================================================================
 acoustic_bank('East   /   south side of arcade', 242.0, 378.0, -17.98, -7.92, 10.37, [-12.3])
 acoustic_bank('East   /   north side of arcade', 242.0, 378.0, 5.92, 15.89, 10.37, [10.7])
 acoustic_bank('East   /   anchor approach', 378.0, 401.0, -17.98, 15.88, 10.37, [-13, -5, 3, 11])

 arc = Mesh(c, 'Arcade   /   column trim, sconces, return grilles & clock')
 for x in range(250, 371, 20):
  for y, dir_y in [(-8.6, 1), (6.6, -1)]:
   for z, d, w, m in [(.31, .62, 1.55, iron), (.668, .095, 1.47, brass), (2.879, .278, 1.431, border), (8.453, .272, 1.442, border), (9.83, .349, 1.585, pale), (9.994, .144, 1.62, trim)]:
    arc.box(m, x, y, z, w, w + .05, d)
   # Terracotta angled bracket uplight sconce on each arcade column (Photo 005/087/090)
   sconce(arc, x, y, dir_y, col_hw=.74)
   # Vertical sage-green structural fascia pilaster rising from 10.37 to 20.0 ft
   yf = -7.70 if dir_y > 0 else 5.70
   arc.box(border, x, yf, 15.18, .42, .22, 9.64)
  if x < 370:
   # Recessed dark HVAC return grilles centered between arcade columns (Photo 090)
   for yf, dir_y in [(-7.62, 1), (5.62, -1)]:
    arc.box(iron, x + 10.0, yf, 13.80, 3.8, .08, 1.60)
    for lv in range(6):
     arc.box(metal, x + 10.0, yf + dir_y * .04, 13.18 + lv * .24, 3.6, .07, .05)
  light(l, 'Arcade   /   reflected light', (x, -1, 9.08), 274, 14, (.95, .89, .82), (x, -1, 18), 7.5)
  light(l, 'Arcade   /   downlight', (x, -1, 15.03), 170, 16, (.84, .9, 1), (x, -1, 0), 9)

 # Seamless smooth cream west gable lining (Z = 10.37 to arch crown) matching the interior wall finish
 g_pts = [(242.28, -8.0, 10.37), (242.28, 6.0, 10.37)] + [
  (242.28, -1.0 + 7.0 * cos(i * pi / 24), 25.20 + 7.0 * sin(i * pi / 24)) for i in range(25)
 ]
 arc.prism(cream, g_pts, (-.16, 0, 0))
 arc.box(pale, 242.24, -1.0, 10.45, .28, 14.2, .18)

 # Iconic round white Roman-numeral Macy's Arcade Clock centered at the exact semicircle origin (Y = -1.0, Z = 25.20 ft)
 cx_ck, cy_ck, cz_ck = 242.30, -1.0, 25.20
 tube(arc, pale, (cx_ck - .04, cy_ck, cz_ck), (cx_ck + .06, cy_ck, cz_ck), 3.25, 48)
 tube(arc, darkmetal, (cx_ck + .04, cy_ck, cz_ck), (cx_ck + .18, cy_ck, cz_ck), 2.82, 48)
 tube(arc, clock_face, (cx_ck + .10, cy_ck, cz_ck), (cx_ck + .21, cy_ck, cz_ck), 2.64, 48)
 tube(arc, darkmetal, (cx_ck + .20, cy_ck, cz_ck), (cx_ck + .25, cy_ck, cz_ck), 2.20, 48)
 tube(arc, clock_face, (cx_ck + .22, cy_ck, cz_ck), (cx_ck + .26, cy_ck, cz_ck), 2.13, 48)
 for h in range(12):
  ang = h * pi / 6
  r_in = 2.19 if h % 3 == 0 else 2.26
  r_out = 2.55
  p0 = (cx_ck + .25, cy_ck + r_in * sin(ang), cz_ck + r_in * cos(ang))
  p1 = (cx_ck + .25, cy_ck + r_out * sin(ang), cz_ck + r_out * cos(ang))
  arc.bar(iron, p0, p1, .15 if h % 3 == 0 else .09, .05, (1, 0, 0))
 # Clock hands (approx. 2:20) + center boss
 tube(arc, iron, (cx_ck + .24, cy_ck, cz_ck), (cx_ck + .36, cy_ck, cz_ck), .15, 16)
 for ang_deg, length, wid in [(70, 1.44, .13), (120, 2.06, .095)]:
  a = rad(ang_deg)
  arc.bar(iron, (cx_ck + .30, cy_ck - .30 * sin(a), cz_ck - .30 * cos(a)), (cx_ck + .30, cy_ck + length * sin(a), cz_ck + length * cos(a)), wid, .045, (1, 0, 0))
 arc.emit(.015)['Basis'] = 'Photos 005/087/090 Macy’s Arcade column sconces, upper fascia grilles & west gable clock centered at vault curvature origin (Z=25.20 ft).'


build_concourse_ceilings()
