"""Redraw the two office sheets. Coordinates in plan feet, SVG page in mm."""
from pathlib import Path
import csv, json, math, subprocess, html, os
from PIL import ImageFont

root=Path(__file__).resolve().parents[1]
plans=root/'plans'
survey=plans/'survey'
font=ImageFont.truetype(os.environ.get('PLAN_FONT','/System/Library/Fonts/Supplemental/Arial.ttf'),100)
ink='#183347'
accent='#14655f'
rust='#9c481d'
out=[]
add=out.append

def group(name):
    add(f'<g id="{name}">')
def end():
    add('</g>')
def line(d,w=.65,color=ink,extra=''):
    add(f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" {extra}/>')
def box(x,y,w,h,fill='none',stroke=ink,sw=.6,extra=''):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')
def txt(x,y,label,size=5,width=100,rot=0,color=ink,bold=False):
    parts=label.split('|')
    size=min(size,width*95/max(font.getlength(v) for v in parts))
    add(f'<g transform="translate({x} {y}) rotate({rot})" fill="{color}" font-size="{size:.3f}" font-weight="{700 if bold else 400}">')
    for i,v in enumerate(parts):
        dy=((i-(len(parts)-1)/2)*1.13+.34)*size
        add(f'<text y="{dy:.3f}">{html.escape(v)}</text>')
    end()
def labels(s,color=ink):
    for row in s.strip().splitlines():
        x,y,w,t=row.split(' ',3)
        txt(float(x),float(y),t,4.9,abs(float(w)),0 if float(w)>0 else -90,color)

# Piecewise registration of the folded sheet at 6.60 s. Each column gives
# observed x at top and bottom, then y at plan levels 260, 0 and -180.
controls=[
    (68, 114, 30, 582, 970),
    (165, 199, 42, 580, 946),
    (254, 267, 55, 574, 930),
    (339, 336, 65, 570, 913),
    (422, 403, 75, 568, 897),
    (500, 483, 86, 562, 884),
    (569, 533, 95, 562, 883),
    (645, 600, 101, 567, 886),
    (715, 668, 104, 571, 891),
    (784, 740, 107, 578, 893),
    (852, 810, 104, 590, 893),
    (918, 879, 104, 598, 894),
    (991, 949, 104, 600, 898),
    (1069, 1019, 104, 602, 905),
    (1146, 1087, 107, 607, 914),
    (1227, 1167, 110, 612, 922),
    (1309, 1252, 114, 616, 930),
    (1395, 1326, 117, 619, 934),
    (1479, 1402, 120, 622, 937),
    (1555, 1472, 123, 624, 940),
    (1627, 1524, 128, 627, 943)]

def register(u,v):
    cols=[]
    for i,(a,b,t,m,l) in enumerate(controls):
        f=(v-t)/(l-t)
        cols.append((a+(b-a)*f,40*i-400,(v-m)*(260/(m-t) if v<m else 180/(l-m))))
    for (u1,x1,y1),(u2,x2,y2) in zip(cols,cols[1:]):
        if u<=u2:
            k=(u-u1)/(u2-u1)
            return round(x1+k*40,1),round(y1+k*(y2-y1),1)
    raise ValueError(u)
def points(s):
    return [tuple(map(int,p.split(','))) for p in s.split()]
def route(s):
    return 'M'+' '.join('%g,%g'%register(*p) for p in points(s))

units=points("""174,114 263,120 267,283 275,426 190,510 236,498 482,510
490,326 498,368 530,395 665,426 727,432 707,169 752,171 704,202
838,317 823,422 892,215 909,243 1031,184 1052,135 1025,360 1024,409 977,408
901,528 1022,534 1083,450 1275,452 1333,428 1384,457 1419,472 1512,487
1534,421 1451,570 1491,570 183,703 186,759 170,829 300,635 288,763 462,606
736,594 1042,663 1094,668 1194,666 1190,698 1210,691 1289,615 1381,662
1381,780 1468,666 1506,716 1493,814 1440,888""")
modules=points("""199,490 341,492 526,414 535,234 700,433 751,183 879,235 1114,274 976,426 1051,409 1053,451 1236,468 1383,475 1485,482 181,782 280,785 282,898 357,755 436,755 558,779 458,626 663,740 720,611 1046,837 1054,870 1119,658 1167,682 1287,599 1300,673 1406,669 1375,737 1414,888""")
cables=[
'199,490 205,443 423,439 514,442 718,457 714,611 709,744 561,729 561,779 484,773 287,808 182,828 181,782',
'341,492 343,443','514,442 534,234','718,457 719,432 711,432 711,408 728,408 739,292 887,300 881,443 1048,451 1049,409',
'739,292 751,183','887,300 886,235 880,235 885,162 1057,165 1045,274 1114,274',
'976,426 1249,435 1246,471 1384,477 1383,493 1492,499 1494,483',
'1246,471 1234,639 1175,636 1170,682 1097,681 1085,806 1077,862 1054,861',
'1240,596 1288,599','1234,639 1367,647 1358,736 1391,737 1383,870 1401,888 1414,888',
'1303,644 1299,673','1367,647 1365,677 1395,678 1396,668','1097,681 1102,656 1119,658',
'1080,840 1046,837','602,733 602,632 458,621','286,808 286,898','357,797 357,755','438,781 438,755']
def base(ecs):
    group('walls')
    for r in csv.DictReader((survey/'walls.csv').open()):
        n=int(r['no'])
        if n>510 or n in [288,289,293,294] or r['kind']=='Opening':continue
        if ecs and (2<=n<=12 or 25<=n<=46 or 52<=n<=54 or 131<=n<=134 or n==253):continue

        x,y,u,v=[float(r[k]) for k in ('x1','y1','x2','y2')]
        thick=r['kind']=='Boundary' or n in [285,286,290,291,292]
        line(f'M{x},{-y}L{u},{-v}',1.45 if thick else (.56 if ecs else .88),ink,
             f'id="W{n}"'+(' stroke-dasharray="4 1 .6 1"' if ecs and r['kind']=='Front' else ''))
    line('M-400.75 178.125v9h-42 M400.75 179.125v8h40',1.4)
    line('M-319 15.4V143H-289V15.4 M-289 143v22.75 M-259 15.4V117H-239.375V15.4 M-239.375 117V161 M-239.375 100.4H-189.125 M-224.45 100.4v16H-189.125 M-226 116.4v20H-189.125 M-319 143v18h-25v4.75',.85)
    if ecs:
        line('M-379.75 -154V-45H-189.375 M-379.75 -155H-340V-45 M-366 -155V-45 M-380 -115H-366 M-239.375 -261V-200 M-260 -200V-45 M-280 -45V-15H-189 M-260 -45V-15 M-350 -45V-15H-380V-45 M-350 -15H-280 M-200 -200V-185H-164 M-189.375 -45V-15')
        line('M121.5 -245.625V-219.625H80.75')
        line('M120 -201h19v23h-19 M182 -15.6V-110H234 M200 -80V-110 M270 56H320')
    end()
    group('structure')
    for ix,x in enumerate(range(-400,401,40)):
        if ecs:
            line(f'M{x} -280V180',.28,'#a4b5b6','stroke-dasharray="7 1 .7 1"')
            add(f'<circle cx="{x}" cy="-288" r="5.3" fill="white" stroke="{ink}" stroke-width=".45"/>')
            txt(x,-288,str(ix+1),5)
        for iy,y in enumerate(range(180,-281,-20)):
            if ecs and ix==0:
                line(f'M-404 {y}H400',.25,'#a4b5b6','stroke-dasharray="7 1 .7 1"')
                txt(-411,y,'ABCDEFGHJKLMNOPQRSTUVWXY'[iy],5)
            if -400<x<400 and -261<y<178 and abs(y)>16 and not (abs(x)<15 or (x==-360 and y>140) or (x==120 and y<-200) or (x==-160 and y>145)):
                add(f'<circle cx="{x}" cy="{y}" r=".69" fill="#65777a"/>')
    end()
    group('anchors')
    txt(-453,-20,'JCPenney',14,140,-90,ink,True)
    txt(450,-20,'Foley’s',14,140,-90,ink,True)
    if not ecs:
        txt(-435,-20,'209,000 S.F.   /   TWO LEVELS',6,170,-90)
        txt(468,-20,'299,000 S.F.   /   TWO LEVELS',6,170,-90)
    txt(225,-215,'Office Max',12,108,0,ink,True)
    txt(225,-201,'22,959 S.F.',5.3)
    if ecs:
        txt(346,-221,'9,977 S.F.',5,60)
    else:
        txt(325,-214,'5,977 S.F.',5,40)
        txt(370,-227,'4,000 S.F.',5,33)
    txt(0,94,'Palais Royal',12,104,0,ink,True)
    txt(0,109,'530|26,913 S.F.' if not ecs else '38,113 S.F.',5)
    end()

def leasing():
    group('lease-labels')
    txt(-316,-211,'Top 40’s|Club',11,92,0,ink,True)
    labels("""-316 -181 64 444|16,928 S.F.
-376 -44 14 456|830 SF
-359 -44 17 454|1,650 SF
-325 -34 43 448|4,150 S.F.
-280 -34 35 446|4,500 S.F.
-248 -45 14 LaLan|Nails|442|1,125 SF
-214 -42 44 Lerner New York|438|11,757 S.F.
-174 -61 26 434|4,114 S.F.
-147 -70 22 One|Price|Clothing|432|2,750 SF
-116 -61 34 428|3,955 S.F.
-89 -110 -61 Lady Footlocker
-89 -61 15 426|1,877 SF
-60 -67 36 Sports Wrap|422|3,394 S.F.
-32 -74 -42 Baskin Robbins|420   750 SF
-17 -76 -38 Sbarro|418   729 SF
-29 -110 18 414|509 SF
-29 -129 18 412|509 SF
-5 -110 22 Tommy’s|Hamburgers
0 -133 29 Pic-nic|Seating
-42 -149 59 Chic-fil-A    408|1,628 S.F.
-35 -166 45 Beauty Lines|407    828 SF
-42 -187 47 Sam Goody|406    3,150 S.F.
-72 -222 96 Piccadilly Cafeteria|402|10,455 S.F.
42 -231 57 276|2,581 S.F.
53 -202 68 FootAction and|FootAction USA|274    4,931 S.F.
108 -204 24 Storage
35 -165 43 272    788 S.F.
35 -153 37 Sesame Hut|270    788 SF
40 -130 35 Steak ’N’ Fries|266    900 SF
40 -110 35 264    700 S.F.
25 -92 27 Two Pesos|262    390 SF
22 -77 22 261|635 S.F.
18 -62 12 260
-1 -61 18 Great|American|Cookie Co.
14 -41 41 Thirsty’s   300 SF
50 -50 18 Graffiti|Plus|258|1,400 SF
77 -50 29 Champs|254|4,640 S.F.
119 -50 47 Walden Books|248|6,987 S.F.
154 -55 -26 Claire’s Boutique
154 -37 10 247|598
171 -33 19 246|2,034 SF
191 -55 -39 Naturalizer Shoe
191 -30 16 244|1,105 SF
217 -40 30 Rainbow|Apparel|242|4,026 SF
285 -40 87 Express/Structure|238|12,283 S.F.
354 -40 31 Casual|Corner|226|6,372 S.F.
386 -40 26 J. Riggings|224|4,000 SF
299 -138 10 240
343 -189 10 201
383 -189 10 200
-386 41 26 702|4,221 SF
-386 82 -46 Kay-Bee Toys
-361 46 20 704|2,358 SF|Visible|Changes
-334 35 27 706|5,001 S.F.
-304 35 27 710|3,818 S.F.
-274 42 27 712|6,273 S.F.|Lane|Bryant
-249 34 17 714|1,600 SF
-249 74 -55 General Nutrition
-214 35 43 718|4,263 S.F.
-208 110 32 730   Opti-care|1,409 S.F.
-212 148 34 734|1,309 S.F.
-338 172 26 Dock
-310 172 15 M–2
-179 96 -52 Court No. 3
-155 34 26 512|1,350 S.F.|Jörman’s
-130 37 19 516|1,000 SF|Connie|Shoes
-110 32 17 518|885 SF
-110 65 -41 Giovanni Clothing
-90 36 18 522|1,700 SF|JW
-67 37 23 524|2,700 SF|Footlocker
-47 34 13 526|575 SF
-22 19 31 Afterthoughts
-145 89 44 506|2,903 S.F.|Radio Shack
-151 139 26 502    1,200 SF|Barchus Barber
-132 130 13 440 SF
-77 122 48 2,086 S.F.
50 14 17 531|800 SF
70 14 17 532|800 SF
90 14 17 533|800 SF
111 17 17 534|800 SF|Hearts|Diamonds
133 32 23 542|2,140 SF
152 38 13 544|500|5-7-9|Shops
168 49 -54 546    Ritz Camera
188 37 21 548|2,125 SF|Zales
213 38 24 550|4,436 SF|Amy’s|Hallmark
238 38 21 552|1,470 SF|Mission|Jewelers
136 131 25 Office
139 162 18 M–3
139 173 18 Security|Office
206 130 71 Texas State Optical   560|2,420 S.F.
238 152 20 564|375 SF
170 155 13 454
218 171 44 562    1,909 SF
285 37 27 314|1,500 S.F.|Candy|&amp; More
310 37 18 320|1,000 SF|Gordons|Jewelry
331 36 19 322|2,560 SF|Payless
358 35 29 324|4,428 SF|Dollar Tree
384 32 19 326|2,200 SF
291 83 30 308|1,686 S.F.
291 105 38 307    1,097 S.F.|Car-lene Research
291 150 35 306|4,288 S.F.
291 170 37 305    600 S.F.|Mash Communications""".replace('&amp;','&'))
    end()
    group('dimensions')
    for y,xs,values in [
        (-32,[-376,-359],'15.00 18.58'),(-20,[-325,-280,-250,-214],'48.83 40.75 20.17 49.83'),
        (-50,[-174,-147,-116,-89,-60],'29.75 24.67 37.58 17.75 40.83'),
        (-34,[50,77,119],'19.92 32.92 54.00'),(-20,[171,191,217,285,354,386],'21.75 18.00 33.67 102.33 35.67 29.17'),
        (32,[-386,-361],'28.58 21.75'),(21,[-334,-304,-274,-249,-214],'30.17 30.00 30.00 20.00 49.75'),
        (21,[-155,-130,-110,-90,-67,-47],'29.08 21.08 19.00 20.92 25.00 14.42'),
        (5,[50,70,90,111],'20.25 20.25 20.25 19.75'),
        (21,[133,152,168,188,213,238],'25.67 14.56 16.00 24.50 26.00 23.75'),
        (23,[285,310,331,358,384],'30.17 20.00 22.00 31.00 21.33'),
        (96,[-214,-67],'49.58 60.58'),(119,[-145],'49.79'),(132,[-208],'29.88'),
        (-203,[-59],'103.21'),(-176,[-45],'70.21'),(-143,[41],'39.89'),(-104,[41],'39.89'),
        (62,[-145,285],'49.79 50.0'),(30,[0],'80.0'),(45,[80],'80.18'),(149,[202],'89.92')]:
        for x,v in zip(xs,values.split()):txt(x,y,v+'′',3.9,12 if x in (-376,-47,152,168) else 15)
    for x,y,v in [(-365,-73,'86.92'),(-346,-69,'86.92'),(-297,-70,'99.92'),(-256,-46,'58.54'),(-256,-122,'99.33'),(-193,-119,'142.0'),(-163,-105,'110.79'),(-138,-110,'110.79'),(-101,-110,'110.79'),(-43,-83,'52.26'),(-109,-181,'40.0'),(-14,-219,'38.33'),(-14,-187,'25.33'),(14,-206,'36.50'),(64,-102,'142.13'),(97,-102,'142.13'),(178,-74,'90.33'),(231,-84,'118.38'),(333,-86,'118.38'),(-375,99,'113.24'),(-353,93,'139.78'),(-322,99,'127.79'),(-292,99,'128.21'),(-262,82,'101.79'),(-236,68,'85.0'),(-192,71,'85.0'),(-166,90,'56.67'),(-104,76,'93.21'),(-84,65,'84.25'),(117,79,'152.67'),(142,77,'84.79'),(157,77,'84.79'),(197,77,'84.79'),(203,77,'84.79'),(338,83,'107.29'),(370,83,'109.71')]:
        txt(x,y,v+'′',3.9,21,-90)
    end()
    group('field-notes')
    for x,y,v in [(-73,-147,'79A'),(147,-24,'109A')]:
        txt(x,y,'#'+v,4.5,9,-8,rust)
    for row in """-376 -100 59
-359 -100 60
-325 -95 63
-280 -90 66/67
-250 -66 72
-222 -150 68/69/70/71
-174 -125 74
-147 -136 75
-116 -129 75A
-89 -77 76
-84 -186 81
-60 -113 86/86A
51 -250 94/105
24 -192 95/95A
50 -81 100
76 -86 102
112 -89 106/107/108
171 -89 109
207 -96 110A
285 -95 115/116/117
354 -113 112
386 -115 114
174 -245 118/119/120/121
366 -264 122/123/124
-386 136 53/54/57
-362 105 55/56/58
-151 52 38
-130 55 35
-110 95 32
-90 87 31
-67 67 28
-47 50 29
-145 107 33
-150 153 36/37
50 27 23C
70 27 23B
90 27 23A
111 33 27
133 55 26
152 63 23
168 83 20/21
188 66 18/19
215 65 17
238 64 14/14B
191 139 16
195 162 15
285 55 12/12A
310 55 7/9
331 70 6
357 58 2
384 55 1
291 72 5
355 151 11, 3A, 3""".splitlines():
        x,y,v=row.split(' ',2)
        x,y=int(x),int(y)
        h=len(v.split('/'))*5.6
        w=23 if ',' in v else 12
        box(x-w/2,y-h/2,w,h,'#f7ebd6','none')
        txt(x,y,'#'+v.replace('/','|'),4.7,w-1,-7,rust)
    for x,y in [(-207,-261),(20,-237),(-401,-64),(-179,161),(260,179),(401,31)]:
        line(f'M{x-4} {y-5}l8 10m-8 0l8 -10',1,rust)
    end()
    group('kiosks')
    for x,y,k,t in [(-145,-25,'GC','Aerial|Communications'),(-72,-25,'BB','Piercing Pagoda|196 S.F.'),(-119,3,'AA','Watch Gallery|288 S.F.'),(97,-14,'FF','Plumb Gold|216 S.F.'),(143,1,'GG','Sunglass Hut|220 S.F.')]:
        box(x-8,y-5,16,10)
        txt(x,y,k,5)
        txt(x+29,y,t,4.6,37)
    end()

def controls_plan():
    # Oval annotations are not keyed as HVAC rectangles in the legend.
    group('unclassified-oval-marks')
    for u,v in points('''154,443 173,443 361,501 393,516 534,246 709,286 725,315 717,383 743,439 766,413 786,450 813,478 851,419 853,462 874,457 902,458 907,309 908,330 906,359 870,393 904,423 1113,286 1068,474 1078,491 1241,483 134,713 139,760 146,811 148,851 151,881 275,802 346,713 385,734 391,773 390,817 396,846 414,823 510,825 555,817 583,617 592,711 658,724 677,728 731,686 727,745 725,840 1074,816 1063,839 1108,701 1275,659 1324,674 1323,719 1352,694 1399,749 1308,883 1356,860'''):
        x,y=register(u,v)
        add(f'<ellipse cx="{x}" cy="{y}" rx="2.4" ry="3.8" fill="none" stroke="#748d91" stroke-width=".55"/>')
    end()
    group('shop-identification')
    labels("""-373 -137 -27 JAN. STOR.
-373 -87 -46 1,020 SF
-353 -98 -58 1,909 S.F.
-299 -94 57 26,650 S.F.
-271 -27 -19 MEN’S WEAR|1,125 SF
-226 -104 -82 LERNER NEW YORK|11,757 S.F.
-210 -218 31 DOCK
-179 -193 16 M–1
-172 -114 -39 4,114 S.F.
-147 -112 -65 PETITE SOPHISTICATE|2,750 S.F.
-116 -96 -61 COUNTRY SEAT|3,955 S.F.
-89 -111 -65 LADY FOOTLOCKER
-50 -88 -38 SPORTS WRAP|3,394 S.F.
-32 -72 -41 BASKIN ROBBINS|750 S.F.
-17 -71 -35 729 S.F.
-29 -110 18 TOMMY’S|HAMBURGERS|519 SF
-29 -129 18 HOT DOGS|509 SF
0 -126 30 COURT No. 5|PIC-NIC|SEATING
-36 -150 35 CHIC-FIL-A|1,628 S.F.
-34 -166 41 BEAUTY LINES|828 SF    407
-34 -188 39 SAM GOODY|3,150 S.F.
-111 -231 73 PICCADILLY CAFETERIA|10,455 S.F.
83 -249 63 WALDEN BOOKS|4,143 S.F.
66 -204 47 FOOTACTION /|FOOTACTION FOR KIDS|3,219 S.F.
135 -225 21 DOCK
130 -191 11 M–4
132 -198 10 V–4
43 -165 32 CORN DOG  788 SF
43 -150 31 SESAME HUT|788 SF
46 -129 25 ARTHUR TREACHER’S|900 SF
46 -110 25 SANDWICHES|700 SF
20 -92 16 TWO PESOS|390 SF
22 -72 22 1,550 SF
50 -59 -38 GRAFFITI PLUS|1,400 SF
74 -125 -40 CHAMPS|4,640 SF
123 -57 -41 2,034 SF
154 -54 -42 CLAIRE’S|598 SF
191 -50 -50 NATURALIZER SHOE|1,105 SF
212 -104 36 WOMAN’S WORLD|4,026 SF
278 -52 67 EXPRESS / STRUCTURE|12,283 S.F.
344 -93 -43 CASUAL CORNER|6,372 SF
385 -71 -45 J. RIGGINGS|4,000 SF
-392 85 -66 KAY-BEE TOYS|4,221 S.F.
-356 68 -60 VISIBLE CHANGES
-334 87 -78 B. DALTON BOOKSELLERS|5,001 S.F.
-304 69 -46 3,818 S.F.
-275 84 -48 LANE BRYANT|6,273 SF
-249 63 -63 GENERAL NUTRITION|1,600 SF
-213 67 37 DEJAIZ|4,263 S.F.
-209 111 29 OPTICAL
-213 149 40 HOUSE OF TRAVEL|1,309 S.F.
-338 172 22 DOCK
-310 172 16 M–2
-179 75 -43 COURT No. 3
-151 52 -24 JÖRMAN’S|1,350 SF
-134 52 -25 CONNIE SHOES|1,000 SF
-110 55 -66 DRESS SHOP|1,700 SF
-90 49 -47 JW   1,700 SF
-70 52 -50 FOOTLOCKER|2,700 SF
-46 42 -25 BROWN BAG|575 SF
-149 83 33 RADIO SHACK|2,903 SF
-154 142 25 BARCHUS|BARBER|1,200 SF
-76 121 38 2,086 S.F.
133 74 -38 2,140 SF
150 77 -37 5-7-9 SHOPS
168 76 -37 1,278 SF
188 68 -42 2,125 SF
212 86 -40 HALLMARK
238 44 -35 1,470 SF
139 162 16 M–3
139 173 16 SECURITY|OFFICE
206 134 64 TEXAS STATE OPTICAL|2,420 S.F.
210 168 42 2,303 SF
282 41 -22 1,500 SF
310 49 -21 1,000 SF
331 72 -62 2,200 SF
356 77 -47 MARGO’S|4,428 SF
384 83 -41 2,200 S.F.
287 85 27 PORTRAIT CENTER|1,686 S.F.
287 106 29 IN TOUCH RESEARCH|1,097 S.F.
290 169 30 600 S.F.""")
    for x,y,ids in [(-370,-49,'454'),(-310,-19,'444'),(-218,-20,'438'),(-173,-50,'434'),(-147,-50,'432'),(-116,-50,'428'),(-89,-50,'426'),(-52,-50,'422'),(50,-35,'258'),(76,-35,'254'),(112,-35,'252'),(154,-35,'247'),(172,-21,'246'),(191,-21,'244'),(211,-21,'242'),(313,-21,'238'),(355,-21,'226'),(385,-21,'224')]:
        txt(x,y,ids,3.5,10,-90)
    for x,n in zip([-386,-362,-334,-304,-274,-249,-214,-155,-130,-110,-90,-67,-47,133,152,168,188,213,238,285,310,331,357,384],'702 704 706 710 712 714 718 512 516 518 522 524 526 542 544 546 548 550 552 314 320 322 324 326'.split()):
        txt(x,32 if x<-350 else 23,n,3.7,11,-90)
    for x,y,t in [(-371,0,'COURT No. 4'),(-140,-15,'COURT No. 2'),(0,-14,'COURT No. 1'),(116,-13,'COURT 6'),(166,-11,'COURT No. 6'),(355,0,'COURT 7')]:
        txt(x,y,t,4.3,42)
    for x,y,t in [(-84,-23,'BB'),(76,-15,'FF'),(141,-3,'GG')]:
        box(x-7,y-4.5,14,9,'white')
        txt(x,y,t,4.3)
    end()
    group('multiplex-cable')
    for i,s in enumerate(cables):
        line(route(s),2.25,ink,f'id="cable-{i+1}" stroke-linejoin="round"')
    end()
    group('ECS-modules')
    for i,p in enumerate(modules):
        x,y=register(*p)
        box(x-9,y-2,18,4,ink,ink,.7,f'id="module-{i+1:02}" rx="2"')
        line(f'M{x-6} {y}h12',.55,'#bfd8d8')
    end()
    group('HVAC')
    bearing=math.radians(json.loads((survey/'site.json').read_text())['bearing_deg_cw_from_north'])
    c,s=math.cos(bearing),math.sin(bearing)
    with (survey/'office-hvac.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['symbol','frame_6.600_u','frame_6.600_v','plan_x_ft','plan_y_ft','world_east_ft','world_north_ft','graphic_axis','reading'])
        for i,(u,v) in enumerate(units,1):
            x,y=register(u,v)
            tag=f'H{i:02}'
            angle=90 if i in (13,14,15) else 0
            add(f'<g id="{tag}" transform="translate({x} {y}) rotate({angle})"><title>{tag} · source pixel {u}, {v}</title>')
            box(-3.2,-7.2,6.4,14.4,'#e2f6f1',accent,.95)
            txt(0,0,tag,4.1,12,-90,accent,True)
            end()
            w.writerow([tag,u,v,x,-y,round(x*c-y*s,1),round(-x*s-y*c,1),'EW' if angle else 'NS','tentative' if i in (11,40,44,46,47,50,54) else 'rectangle'])
    end()

def inset():
    group('site-inset')
    add('<g transform="translate(-474 -298) scale(.282 .258)">')
    line('M2 83L162 4 301 52 343 101 304 127 39 123Z M-1 75L160 0 M42 130L342 133 M307 49L351 99',1.4)
    line('M94 53h24v8h36v-5h21v8h42v-5h51v41h-57v-5h-71v5H94Z M118 61V99 M211 64V95 M118 79H211 M145 62V79 M173 79V95',1.5)
    for a,b,y,h in [(48,275,104,15),(51,88,68,30),(138,215,38,15),(226,273,46,9),(276,315,79,29)]:
        for x in range(a,b,6):line(f'M{x} {y}v{h}',.9)
    for i in range(7):line(f'M{40+i*5} {109-i*6}h{-9-i*3} M276 {70+i*6}h{28+i*4}',1)
    for i in range(9):line(f'M{83+i*8} {48-i*4}v{7+i*2}',1)

    end()
    txt(-456,-257,'SITE PLAN',5.5,36,0,ink,True)
    line('M-475 -253h38 M-431 -260l8 3 -4 1 -1 4Z',.8)
    end()

def footer(ecs):
    group('title-block')
    box(-474,193,948,41,'#f1f5f3',ink,.7)
    line('M-265 193v41 M-28 193v41 M210 193v41',.55)
    txt(-370,205,'Northwest Mall',11,190,0,ink,True)
    txt(-370,216,'HOUSTON, TEXAS     /     MANAGEMENT OFFICE     •     0'+('1' if ecs else '2'),4.7,188)
    txt(-370,226,'Multiplex cable and HVAC' if ecs else 'Mall shop leasing plan',6.5,190,0,accent,True)
    if ecs:
        for y,n in [(203,'Multiplex cable'),(214,'E.C.S. modules'),(225,'H.V.A.C. units')]:
            txt(-130,y,n,5.5,104)
        line('M-237 203H-190',2.25)
        box(-221,212,18,4,ink,ink,.7,'rx="2"')
        box(-220,222,14,6,'#e2f6f1',accent,.95)
        txt(90,201,'KIOSKS    /    SQUARE FEET',5.4,200,0,ink,True)
        txt(90,216,'BB     Piercing Pagoda     348     •     FF     Plumb Gold     414|GG     Sunglass Hut     220',5.2,211)
        txt(340,203,'H01–H54 are restoration IDs. Positions are approximate.',5.3,245,0,accent,True)
        txt(340,214,'Rectangle sizes are symbolic. Small device codes are omitted.',4.9,243)
    else:
        txt(-146,202,'GROSS LEASABLE AREA    /    SQUARE FEET',5.5,210,0,ink,True)
        txt(-146,217,'Mall shops    207,969      •      Foley’s    299,000      •      JCPenney    209,000|OfficeMax    22,959      •      Palais Royal    26,913      •      Total    765,841',5.1,214)
        txt(90,202,'FIELD MARKS',5.5,177,0,rust,True)
        txt(90,217,'Ochre numbers and crosses transcribe handwritten marks.|Faint or obscured entries have been left out.',5.2,222)
        txt(340,203,'Frontages and depths in feet    /    Areas in square feet',5.4,243,0,accent,True)
        txt(340,214,'Site inset is schematic. Dimensions follow the source sheet.',5,240)
    txt(340,225,'UNDATED     •     VECTOR RESTORATION     /     FOR REFERENCE ONLY',4.5,244)
    end()
    line('M-466 165v-4h25v4h25v-4',.8)
    for x,v in [(-466,'0'),(-441,'25'),(-416,'50 ft')]:txt(x,172,v,4.5,16)
    txt(-438,137,'PLAN  Y',4.7,32)
    line('M-438 129V104l-3 7 3 -2 3 2 -3 -7',.85)

if __name__=='__main__':
    pdfs=[]
    for ecs in (True,False):
        name='Northwest-'+('Multiplex' if ecs else 'Leasing')
        out.clear()
        add('<svg xmlns="http://www.w3.org/2000/svg" width="292608mm" height="164592mm" viewBox="0 0 292608 164592">')
        add(f'<title>{name} · Houston, Texas</title><desc>Undated office sheet restored from video. Dimensions in millimetres. Same plan origin as Northwest-Plan.svg.</desc>')
        add('<g transform="translate(146304 91440) scale(304.8)" font-family="Arial, sans-serif" text-anchor="middle" stroke-linejoin="round">')
        box(-480,-300,960,540,'#fffef9','none')
        base(ecs)
        if ecs:controls_plan()
        else:
            inset()
            leasing()
        footer(ecs)
        end()
        add('</svg>')
        svg=plans/(name+'.svg')
        svg.write_text('\n'.join(out)+'\n')
        subprocess.run(['rsvg-convert','-f','pdf','-w','48in','-h','27in','-o',str(svg.with_suffix('.pdf')),str(svg)],check=True)
        pdfs.append(str(svg.with_suffix('.pdf')))
    subprocess.run(['pdfunite',*pdfs,str(plans/'Northwest-Office-Plans.pdf')],check=True)
