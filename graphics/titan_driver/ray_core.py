"""CPU reference geometry for R05; not hardware ray tracing."""
import math
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def scale(a,s): return tuple(x*s for x in a)
def normalize(a):
    n=math.sqrt(dot(a,a))
    if not math.isfinite(n) or n==0: raise ValueError("invalid direction")
    return scale(a,1/n)
def sphere_hit(origin,direction,center,radius,minimum=1e-5,maximum=math.inf):
    if not math.isfinite(radius) or radius<=0: raise ValueError("invalid radius")
    d=normalize(direction)
    oc=sub(origin,center)
    b=dot(oc,d)
    disc=b*b-dot(oc,oc)+radius*radius
    if disc<0: return None
    root=math.sqrt(disc)
    for t in (-b-root,-b+root):
        if minimum<=t<=maximum:
            point=add(origin,scale(d,t))
            return t,point,normalize(sub(point,center))
    return None
def reflect(direction,normal):
    d,n=normalize(direction),normalize(normal)
    return sub(d,scale(n,2*dot(d,n)))
def shadowed(point,light,spheres):
    delta=sub(light,point)
    distance=math.sqrt(dot(delta,delta))
    if distance<=2e-5: return False
    return any(sphere_hit(point,delta,c,r,maximum=distance-1e-5) is not None for c,r in spheres)
