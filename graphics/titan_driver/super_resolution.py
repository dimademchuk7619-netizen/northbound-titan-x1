"""CPU spatial RGB upscaling reference; no temporal reconstruction."""
import numpy as np

def upscale(image, width, height, sharpen=0.0):
    a=np.asarray(image)
    if a.ndim!=3 or a.shape[2]!=3 or a.dtype!=np.uint8 or min(a.shape[:2])<1:
        raise ValueError("expected nonempty uint8 RGB")
    if type(width) is not int or type(height) is not int or min(width,height)<1 or width*height>16777216:
        raise ValueError("invalid output dimensions")
    if not 0<=sharpen<=1:
        raise ValueError("invalid sharpening")
    h,w=a.shape[:2]
    x=np.clip((np.arange(width)+0.5)*w/width-0.5,0,w-1)
    y=np.clip((np.arange(height)+0.5)*h/height-0.5,0,h-1)
    x0=x.astype(int); x1=np.minimum(x0+1,w-1)
    y0=y.astype(int); y1=np.minimum(y0+1,h-1)
    wx=(x-x0)[None,:,None]; wy=(y-y0)[:,None,None]
    top=a[y0[:,None],x0]*(1-wx)+a[y0[:,None],x1]*wx
    bot=a[y1[:,None],x0]*(1-wx)+a[y1[:,None],x1]*wx
    out=top*(1-wy)+bot*wy
    if sharpen:
        p=np.pad(out,((1,1),(1,1),(0,0)),mode="edge")
        blur=(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])/4
        out=out+sharpen*(out-blur)
    return np.rint(np.clip(out,0,255)).astype(np.uint8)
