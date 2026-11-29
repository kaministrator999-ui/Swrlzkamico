import numpy as np

def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)

def paint(p,uv,f,src):
 H,W=src.shape[:2];out=src.copy();occupied=np.zeros((H,W),bool)
 for ids in f:
  aa,bb,cc=uv[ids]*[W,-H]+[0,H]
  x0=max(0,int(np.floor(min(aa[0],bb[0],cc[0]))));x1=min(W,int(np.ceil(max(aa[0],bb[0],cc[0])))+1)
  y0=max(0,int(np.floor(min(aa[1],bb[1],cc[1]))));y1=min(H,int(np.ceil(max(aa[1],bb[1],cc[1])))+1)
  if x1<=x0 or y1<=y0:continue
  xx,yy=np.meshgrid(np.arange(x0,x1,dtype=np.float32)+.5,np.arange(y0,y1,dtype=np.float32)+.5)
  det=(bb[1]-cc[1])*(aa[0]-cc[0])+(cc[0]-bb[0])*(aa[1]-cc[1]);assert abs(det)>1e-10
  u=((bb[1]-cc[1])*(xx-cc[0])+(cc[0]-bb[0])*(yy-cc[1]))/det;v=((cc[1]-aa[1])*(xx-cc[0])+(aa[0]-cc[0])*(yy-cc[1]))/det
  inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7);sl=np.s_[y0:y1,x0:x1];occupied[sl]|=inside
  tri=p[ids];X,Y,Z=np.moveaxis(u[...,None]*tri[0]+v[...,None]*tri[1]+(1-u-v)[...,None]*tri[2],2,0);A=abs(X)
  c=src[sl].astype(np.float32);r,g,b=np.moveaxis(c,2,0);lum=.2126*r+.7152*g+.0722*b
  gold=smooth((r-b-13)/32)*smooth((g-b-5)/21);cyan=smooth((g-r-13)/38)*smooth((b-r-10)/40);violet=smooth((b-g-14)/40)*smooth((r-g-8)/35)
  def mix(a,d,w):return a*(1-w[...,None])+np.asarray(d)*w[...,None]
  grain=(np.sin(X*265+Y*192+Z*151)*np.sin(X*171-Y*293+Z*89)+np.sin(X*413-Y*107+Z*233)*.45)
  sweep=np.sin(Y*9+abs(X)*3+Z*5)*2.5
  if ids.max()<6763:
   skin=smooth((Y-4.12)/.15)*smooth((Z-.04)/.09)*smooth((.29-A)/.06)
   neutral=np.stack([25+lum*.73,34+lum*.80,49+lum*.91],2)
   neutral+=(grain*1.6+sweep)[...,None]
   def edge(d,w=.005):return np.exp(-(d/w)**2)
   def gate(a,b,y):return smooth((y-a)/.07)*smooth((b-y)/.07)
   front=smooth((Z-.03)/.12);back=smooth((-Z-.04)/.10)
   chest=gate(3.16,3.72,Y)*front*smooth((.49-A)/.12)
   center=np.exp(-((A-.205)/.12)**2-((Y-3.45)/.16)**2)*chest
   # Remove the faux painted light on both chest pads, preserve central cyan trunk line.
   pad=gate(3.23,3.65,Y)*front*smooth((A-.065)/.075)*smooth((.42-A)/.08)
   cyan*=1-pad
   mid=gate(2.43,3.19,Y)*smooth((.43-A)/.08)
   lowerlimb=gate(.36,1.93,Y)*smooth((A-.1)/.08)
   upperlimb=gate(.70,2.14,A)*smooth((.24-abs(Y-3.65))/.10)
   secondary=np.clip(mid*.72+lowerlimb*.57+upperlimb*.50,0,1)
   torso=gate(2.48,3.25,Y)*smooth((.42-A)/.09)*(front+back)
   line=np.zeros_like(Y);lip=np.zeros_like(Y)
   for k in (2.62,2.83,3.04):
    d=Y-k-.18*(A-.14);w=torso*smooth((A-.065)/.055)
    line=np.maximum(line,edge(d,.006)*w);lip=np.maximum(lip,edge(d-.012,.005)*w)
   arm=gate(.65,2.18,A)*smooth((.18-abs(Y-3.65))/.09)
   for k in (.88,1.22,1.60,1.94):
    d=A-k-.16*Z;line=np.maximum(line,edge(d,.007)*arm);lip=np.maximum(lip,edge(d-.014,.006)*arm)
   leg=gate(.35,1.92,Y)*smooth((A-.09)/.07)*smooth((.63-A)/.10)
   for k in (.48,.83,1.34,1.72):
    d=Y-k-.25*(A-.30);line=np.maximum(line,edge(d,.007)*leg);lip=np.maximum(lip,edge(d-.015,.006)*leg)
   neutral=mix(neutral,[15,20,31],line*.73);neutral=mix(neutral,[100,117,141],lip*.34)
   neutral=mix(neutral,[40,52,71],pad*.82)
   # Broad ceramic fields and a fine gasket border.
   chestD=np.sqrt(((A-.215)/.135)**2+((Y-3.44)/.20)**2)
   chestfield=(1-smooth((chestD-.77)/.11))*front
   neutral=mix(neutral,[67,78,100],chestfield*.7)
   neutral=mix(neutral,[13,20,31],edge(chestD-.88,.043)*front*.7)
   neutral=mix(neutral,[111,123,144],edge(chestD-.81,.033)*front*.52)
   panel=(1-smooth((abs(A-.18)-.12)/.05))*torso
   panel*=.50+.50*np.cos((Y-2.62)*np.pi*2/.21)
   neutral=mix(neutral,[44,58,81],panel*.52)
   limbfield=(arm*.60+leg*.46)*smooth((abs(Z)-.015)/.065)
   neutral=mix(neutral,[55,68,89],np.clip(limbfield,0,1)*.44)
   goldtone=np.stack([np.clip(90+lum*.85,0,255),np.clip(55+lum*.74,0,255),np.clip(22+lum*.45,0,255)],2)
   goldtone+=grain[...,None]*2.0
   goldtone=mix(goldtone,[113,96,79],secondary*.77)
   cyantone=np.stack([13+lum*.14,73+lum*.92,100+lum*.95],2)
   violettone=np.stack([50+lum*.70,14+lum*.28,91+lum*.86],2)
   d=mix(neutral,goldtone,gold);d=mix(d,cyantone,cyan);d=mix(d,violettone,violet*.86)
   oldglow=smooth((g-r-3)/13)*smooth((b-r-2)/15)*pad
   d=mix(d,neutral,oldglow)
   face=c*np.array([1.20,1.13,1.13])+np.array([12,9,10]);d=mix(d,face,skin*(1-gold)*(1-cyan)*(1-violet))
  else:
   alloy=np.stack([np.clip(78+lum*.95,0,255),np.clip(43+lum*.83,0,255),np.clip(17+lum*.48,0,255)],2)
   neutral=np.stack([21+lum*.84,28+lum*.89,43+lum*.94],2)
   d=mix(neutral,alloy,gold);d=mix(d,c*np.array([1.08,1.02,1.10])+[4,2,7],np.maximum(violet,cyan))
   d+=grain[...,None]*1.4
  out[sl][inside]=np.uint8(np.clip(d,0,255))[inside]
 known=occupied.copy()
 for _ in range(8):
  nk=known.copy()
  for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
   take=(~nk)&np.roll(known,(dy,dx),(0,1))
   if dy==1:take[0,:]=False
   if dy==-1:take[-1,:]=False
   if dx==1:take[:,0]=False
   if dx==-1:take[:,-1]=False
   out[take]=np.roll(out,(dy,dx),(0,1))[take];nk[take]=True
  known=nk
 return out,dict(paintedPixels=int(occupied.sum()),changedPixels=int(np.any(src!=out,axis=2).sum()),geometryUnchanged=True)
