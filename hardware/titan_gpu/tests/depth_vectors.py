"""Independent exact scanline interpolation, using no RTL edge equations."""
from fractions import Fraction as F

def project(p):
    x,y,z = p
    if not z:
        return None
    u,v = 32+int(F(32*x,z)),16+int(F(32*y,z))
    if not (-128<=u<=127 and -128<=v<=127):
        return None
    return (u,v,4095//z)

def reference(faces):
    buf = [(0,0x0b1229)]*2048
    for a,b,c,color in faces:
        verts = list(map(project,(a,b,c)))
        if None in verts:
            continue
        for y in range(32):
            cuts = []
            for p,q in zip(verts,verts[1:]+verts[:1]):
                if min(p[1],q[1]) <= y < max(p[1],q[1]):
                    t = F(2*y+1-2*p[1],2*(q[1]-p[1]))
                    cuts.append(tuple(p[k]+t*(q[k]-p[k]) for k in (0,2)))
            if not cuts:
                continue
            (l,zl),(r,zr) = sorted(cuts)
            for x in range(64):
                s = F(2*x+1,2)
                if l <= s < r:
                    depth = int(zl+(zr-zl)*(s-l)/(r-l))
                    if depth > buf[y*64+x][0]:
                        buf[y*64+x] = (depth,color)
    return buf

# A floating hexagonal crystal between two distant peaks.
top,base = (0,-14,32),(0,10,32)
ring = [(-10,-3,32),(-3,-2,23),(4,-2,24),(10,-3,32),(5,-4,40),(-5,-4,40)]
scene = [
    ((-76,32,64),(-43,-9,64),(-6,32,64),0x293968),
    ((-43,-9,64),(-36,32,64),(-6,32,64),0x495487),
    ((9,32,64),(48,-15,64),(75,32,64),0x37457A),
    ((48,-15,64),(43,32,64),(75,32,64),0x222957),
    ((-64,21,64),(64,21,64),(64,32,64),0x182446),
    ((-64,21,64),(64,32,64),(-64,32,64),0x182446),
    ((-24,25,64),(24,25,64),(2,29,64),0x307886)]
for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
    scene += [(top,a,b,[0x97FFF3,0x42DBE4,0x189BCD,0x116698,0x124079,0x397ABA][i]),
              (base,b,a,[0x1785BC,0x3659BE,0x693BB0,0x361966,0x492378,0x252A6D][i])]
cross = [((-12,-6,16),(24,-12,32),(0,12,32),0xEE5522),
         ((-24,-12,32),(12,-6,16),(0,12,32),0x33CCEE)]
special = [cross[0],(*cross[0][:3],0xFFFFFF),
           ((0,0,0),(-8,6,8),(9,3,8),1),
           ((127,0,1),(-8,6,8),(9,3,8),2),
           ((0,0,32),(1,1,32),(2,2,32),3)]
assert reference(special)==reference(cross[:1])
for group in [scene,cross]:
    assert reference(group)==reference(group[::-1])
assert {c for z,c in reference(cross) if z}=={0xEE5522,0x33CCEE}

with open('depth_rom.hex','w') as rom, open('depth_ref.hex','w') as ref:
    for faces in [scene,scene[::-1],cross,cross[::-1],special]:
        assert 1<=len(faces)<=32
        print(f'{len(faces)-1:024x}',file=rom)
        for a,b,c,color in faces:
            print(bytes(i&255 for i in a+b+c).hex()+f'{color:06x}',file=rom)
        for _ in range(32-len(faces)):
            print('0'*24,file=rom)
        for z,color in reference(faces):
            print(f'{z:03x}{color:06x}',file=ref)
