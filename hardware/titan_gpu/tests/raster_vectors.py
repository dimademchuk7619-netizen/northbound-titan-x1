"""Generate ROM data and independent scanline expectations for Icarus."""
from fractions import Fraction
from random import Random

# Faceted sails on an alpine lake. Adjacent triangles share exact vertices.
scene = [
    (0,0,64,0,64,32,0xF79071), (0,0,64,32,0,32,0xF79071),
    (0,0,64,0,0,14,0xCC6380),
    (44,4,50,4,55,9,0xFFE5AB), (44,4,55,9,39,9,0xFFE5AB),
    (39,9,55,9,50,14,0xFFE5AB), (39,9,50,14,44,14,0xFFE5AB),
    (-8,20,13,6,36,20,0x70456E), (13,6,20,20,36,20,0xA45470),
    (13,6,8,10,19,10,0xFFE5CB), (31,20,55,11,72,20,0x855276),
    (-5,11,24,20,-5,20,0x392F58), (42,20,69,14,69,20,0x392F58),
    (0,20,64,20,0,32,0x307997), (64,20,64,32,0,32,0x307997),
    (0,24,56,32,0,32,0x1C496F), (39,21,56,21,48,22,0xFFCA86),
    (42,23,53,23,46,24,0xFFAA74), (31,3,31,21,17,21,0xFFF3CF),
    (31,3,31,21,27,21,0xFFC288), (33,8,42,21,33,21,0xFFDDAB),
    (15,22,44,22,39,26,0x192442), (15,22,39,26,21,26,0x192442),
    (24,27,39,27,35,29,0x16385A), (7,23,17,23,12,24,0x77CDD2),
    (46,28,63,28,52,29,0x77CDD2)
]
assert len(scene) <= 32

def spans(face, y):
    a,b,c = (face[i:i+2] for i in (0,2,4))
    cuts = []
    for (x0,y0),(x1,y1) in ((a,b),(b,c),(c,a)):
        if min(y0,y1) <= y < max(y0,y1):
            cuts.append(2*x0 + Fraction((2*y+1-2*y0)*(x1-x0), y1-y0))
    return sorted(cuts) if cuts else (0,0)

def pack(face):
    return ''.join(f'{v & 255:02x}' for v in face[:6]) + f'{face[6]:06x}'

with open('faces.hex','w') as rom, open('pixels.hex','w') as pixels:
    print(f'{len(scene)-1:018x}',file=rom)
    for face in scene:
        print(pack(face),file=rom)
    for _ in range(32-len(scene)):
        print('0'*18,file=rom)
    for y in range(32):
        row = [0x101020]*64
        for face in scene:
            lo,hi = spans(face,y)
            for x in range(64):
                if lo <= 2*x+1 < hi:
                    row[x] = face[6]
        for color in row:
            print(f'{color:06x}',file=pixels)

rng = Random(501)
with open('points.hex','w') as points:
    def emit(face,x,y):
        lo,hi = spans(face,y)
        print(pack((*face,0))[:12]+f'{x:02x}{y:02x}{int(lo<=2*x+1<hi)}',file=points)
    for y in range(32):
        for x in range(64):
            for face in [(0,0,32,0,32,32),(0,0,32,32,0,32),
                         (0,0,1,1,2,2),(-128,-128,127,-128,127,127)]:
                emit(face,x,y)
                emit(face[:2]+face[4:]+face[2:4],x,y)
    for _ in range(4096):
        emit(tuple(rng.randrange(-128,128) for _ in range(6)),
             rng.randrange(64),rng.randrange(32))
