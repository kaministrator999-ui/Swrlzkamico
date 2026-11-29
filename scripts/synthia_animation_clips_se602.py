"""Native rotational animation library for Synthia; locomotion is in-place."""
import math,copy
def clips():
 def stance(d=.92,elbow=.25):
  z={'upper_arm_pos':[0,0,-d],'upper_arm_neg':[0,0,d],'forearm_pos':[0,-elbow,0],'forearm_neg':[0,elbow,0]}
  for side,sg in [('pos',-1),('neg',1)]:
   for digit in ['index','middle','ring','pinky','thumb']:
    z[digit+'_prox_'+side]=[0,0,sg*.18];z[digit+'_dist_'+side]=[0,0,sg*.14]
  return z
 def walk(t,run=False):
  v=math.sin(t*2*math.pi);d=stance(.95 if run else .90,.70 if run else .25);amp=.48 if run else .29
  for side,sg in [('pos',1),('neg',-1)]:
   q=v*sg;d['thigh_'+side]=[-amp*q,0,0];d['shin_'+side]=[.10+(.66 if run else .40)*max(0,-q),0,0];d['foot_'+side]=[-.10-(.24 if run else .16)*max(0,-q),0,0];d['upper_arm_'+side]=[(-.40 if run else -.23)*q,0,-sg*(.95 if run else .90)]
  d['spine']=[.07 if run else .02,.08*v,0];d['head']=[-.05 if run else -.02,-.04*v,0];return d
 def idle(t):
  d=stance();d['chest']=[.025*math.sin(t*2*math.pi),0,0];d['head']=[0,.06*math.sin(t*2*math.pi),0];return d
 def guard(t):
  d=stance(.76,.65);d['thigh_pos']=[-.18,0,.06];d['thigh_neg']=[.10,0,-.06];d['shin_pos']=[.28,0,0];d['shin_neg']=[.22,0,0];d['foot_pos']=[-.20,0,0];d['foot_neg']=[-.20,0,0];d['upper_arm_pos']=[-.20,-.23,-.76];d['upper_arm_neg']=[-.20,.23,.76];d['spine']=[.06,.045*math.sin(t*2*math.pi),0];return d
 def ability(t):
  b=math.sin(math.pi*t)**2;d=guard(t);d['upper_arm_pos']=[-.10,-.35*b,-.76+.30*b];d['upper_arm_neg']=[-.10,.35*b,.76-.30*b];d['forearm_pos']=[0,-.65-.25*b,0];d['forearm_neg']=[0,.65+.25*b,0];d['head']=[-.10*b,0,0]
  for side,sg in [('pos',-1),('neg',1)]:
   for digit in ['index','middle','ring','pinky','thumb']:
    d[digit+'_prox_'+side]=[0,0,sg*(.18+.24*b)];d[digit+'_dist_'+side]=[0,0,sg*(.14+.22*b)]
  return d
 result={}
 for name,label,dur,loop,n,fn in [('idle','Synthia · Idle',3.,True,8,idle),('walk','Synthia · Walk in place',1.2,True,12,walk),('run','Synthia · Run in place',.8,True,12,lambda t:walk(t,True)),('guard','Synthia · Combat ready',2.,True,8,guard),('forge','Synthia · Energy forge',2.,False,10,ability)]:
  keys=[dict(time=round(dur*k/n,6),pose={b:[round(v,7) for v in xyz] for b,xyz in fn(k/n).items()}) for k in range(n+1)]
  if loop:keys[-1]['pose']=copy.deepcopy(keys[0]['pose'])
  result[name]=dict(label=label,duration=dur,loop=loop,timeline=keys)
 return result
