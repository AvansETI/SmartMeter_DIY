import numpy as np
from stl import mesh
from PIL import Image, ImageDraw
import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","out")+"/"
base=mesh.Mesh.from_file(R+"base.stl").vectors.astype(float); lid=mesh.Mesh.from_file(R+"lid.stl").vectors.astype(float)
def rot(elev,azim):
    a,e=np.radians(azim),np.radians(elev)
    f=-np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f)
    return np.array([r,u,-f])
def render(parts,elev,azim,w=900,h=680,scale=None,center=(33,24,16)):
    M=rot(elev,azim); light=np.array([0.3,0.5,0.85]); light/=np.linalg.norm(light)
    img=np.full((h,w,3),255,np.uint8); zb=np.full((h,w),-1e9)
    for v,col,dz in parts:
        v=v.copy(); v[:,:,2]+=dz
        c=(v-np.array(center))@M.T
        n=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        keep=n[:,2]>0
        sh=0.35+0.65*np.clip(n@light,0,1)
        s=scale or min(w,h)/80
        sx=c[:,:,0]*s+w/2; sy=h/2-c[:,:,1]*s+ (0); z=c[:,:,2]
        for i in np.nonzero(keep)[0]:
            x=sx[i];y=sy[i]
            x0,x1=int(max(0,np.floor(x.min()))),int(min(w-1,np.ceil(x.max())))
            y0,y1=int(max(0,np.floor(y.min()))),int(min(h-1,np.ceil(y.max())))
            if x1<x0 or y1<y0: continue
            d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(d)<1e-9: continue
            X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            l1=((y[1]-y[2])*(X-x[2])+(x[2]-x[1])*(Y-y[2]))/d
            l2=((y[2]-y[0])*(X-x[2])+(x[0]-x[2])*(Y-y[2]))/d
            l3=1-l1-l2
            m=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6)
            if not m.any(): continue
            zz=l1*z[i,0]+l2*z[i,1]+l3*z[i,2]
            sub=zb[y0:y1+1,x0:x1+1]; upd=m&(zz>sub)
            sub[upd]=zz[upd]
            img[y0:y1+1,x0:x1+1][upd]=np.clip(np.array(col)*sh[i]*255,0,255).astype(np.uint8)
    return Image.fromarray(img)
G=(0.80,0.80,0.84); B=(0.25,0.55,0.88)
views=[("Assembled",[(base,G,0),(lid,B,0)],35,-70, None),
       ("Lid: flat top with engraved logo and texts, LED hole",[(lid,B,0)],60,-90,10.5),
       ("Exploded (lid raised, base open)",[(base,G,0),(lid,B,24)],35,-70, 6.2),
       ("Base from above (standoffs with pins)",[(base,G,0)],55,-70,None)]
tiles=[]
for t,p,e,a,sc in views:
    im=render(p,e,a,scale=sc); d=ImageDraw.Draw(im); d.text((10,8),t,fill=(0,0,0)); tiles.append(im); print(t,flush=True)
W=Image.new("RGB",(1800,1360),"white")
for i,im in enumerate(tiles): W.paste(im,((i%2)*900,(i//2)*680))
W.save("enclosure.png")
