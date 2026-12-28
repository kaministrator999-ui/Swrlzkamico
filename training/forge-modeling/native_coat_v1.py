"""Deterministic sRGB coat maps for native animal UV strips.

Signed pigment levels blend dark guard hairs, the selected coat dye and pale
underfur. Their indices are independent of dye, so changing a part's color
cannot shift a marking. No camera direction or lighting enters the map.
"""
from functools import lru_cache
from math import cos, exp, floor, sin, tau
import re

from native_detail_v1 import _indexed_texture

_SPECIES = frozenset("wolf fox dog cat lynx tiger leopard lion sheep deer horse rabbit bear goat".split())
_PATTERNS = frozenset("solid sable tuxedo striped spotted dapple roan wool".split())
_SIZE = {"body": (273, 224), "face": (225, 144), "tail": (89, 176),
         "foreleg": (73, 128), "hindleg": (81, 128), "paw": (57, 64), "sock": (57, 64),
         "ear": (65, 96), "ruff": (113, 96), "mane": (81, 144)}


def _fade(x):
    if x <= 0: return 0.
    if x >= 1: return 1.
    return x*x*(3-2*x)


def _band(x, width, feather):
    return _fade((width - abs(x))/feather + .5)


def _spot(u, v, d, pattern, species):
    # Staggered rosettes. Wrap the angular lattice while allowing unlike
    # flanks. Fawns carry pale flecks instead of dark rosettes.
    x = 13*u + .19*sin(28*v + 3*d)
    y = 10*v + .18*sin(4*tau*u - 10*v)
    row = floor(y)
    x += .5*(row % 2)
    col = floor(x)
    seed = (col % 13)*41 + row*63
    dx = x - col - .5 + .1*sin(seed)
    dy = y - row - .5 + .1*cos(seed)
    rr = (dx*dx + dy*dy)*(.97 + .26*sin(4*seed))
    if pattern == "dapple":
        return .35*exp(-rr*17) - .14*exp(-rr*4)
    if species == "deer":
        return .86*_fade((.044-rr)*48)*_fade((d-.08)*7)
    if species == "leopard":
        outer = _fade((.112-rr)*25)
        gap = _fade((rr-.035)*56)*_fade(.8+sin(seed+dx*10+dy*5))
        return -outer*(.16+.84*gap)
    return -.9*_fade((.089-rr)*25)


def _stripes(v, d, tiger):
    # Follow the rib cage. Each stroke can fork and tapers to a pointed end.
    x = 13*v + .28*sin(6*d + 13*v) + .7*d*d + .10*sin(18*d + 26*v)
    rib = floor(x + .5)
    taper = .66 + .18*cos(7*rib)
    width = (.105 + .05*sin(19*rib) + .06*cos(13*d+rib))*_fade((taper-d)*6)
    fork = _band(x-rib-.15-.19*d, .049, .08)*_band(d-.32, .22, .17)
    return -(1. if tiger else .71)*max(_band(x-rib, width, .085)*_fade(width*24), .8*fork)


def _saddle(species, pattern, u, v, d):
    if pattern == "sable":
        back = .29+.055*sin(v*11)+.06*cos(v*19)
        return -(.11 if species=="fox" else .56)*_fade(.64+(back-d)*3.4)
    if pattern == "striped":
        return _stripes(v,d,species=="tiger")
    if pattern in ("spotted","dapple"):
        return _spot(u,v,d,pattern,species)
    if pattern == "roan":
        return .17+.034*sin(21*v + 9*d)
    if pattern == "wool":
        a = 23*tau*u + 1.6*sin(87*v+8*d)
        return .060*sin(a + 2*cos(102*v+sin(a)))+.038*cos(103*v+2*cos(a))
    return 0.


def _head(species, pattern, d, v):
    # The dorsal seam splits the eye pair. The pale throat broadens toward
    # the muzzle, with a swept bridge between the eyebrow markings.
    cheek = .59-.21*_fade((v-.55)*3.6)+.065*sin(9*v)
    throat = _fade((d-cheek)*9)
    brow = _band(d-.298-.15*(v-.52),.048,.088)*_band(v-.5,.107,.115)
    mask = _band(d-.411+.18*(v-.5),.074,.129)*_band(v-.5,.136,.20)
    if pattern == "solid":
        return .12*throat+.09*brow-.14*mask
    if pattern == "tuxedo":
        blaze = _fade((.057+.156*_fade((v-.55)*3)-d)*26)*_fade((v-.34)*7)
        return max(throat,blaze)-.20*mask
    if pattern in ("striped","spotted") and species not in ("deer","horse"):
        stripe = .35+.43*(.5-v)
        lines = _band(d-stripe,.022,.032)+_band(d-stripe-.109,.024,.038)
        cheek_stripes = _fade((.51-v)*13)*_fade((v-.11)*10)*lines
        crown = _band(d-.14-.044*sin(v*13),.04,.046)*_fade((.55-v)*9)
        liner = _band(d-.405-.37*(v-.54),.019,.052)*_band(v-.615,.096,.07)
        return .85*throat+.82*brow-.76*(cheek_stripes+crown+liner)-.61*mask
    if species in ("horse","goat","sheep","deer"):
        return .16*throat+.24*brow-.36*mask-.51*_fade((v-.75)*4)
    blaze = _band(d,.045+.038*cos(v*12),.05)*_band(v-.54,.26,.09)
    return .89*throat+.61*brow-.56*mask+.29*blaze-.22*_fade((.37-v)*4)


def _pigment(species, pattern, role, u, v, d):
    if role == "face":
        return _head(species,pattern,d,v)
    if role == "body":
        p = _saddle(species,pattern,u,v,d)
        if pattern == "tuxedo":
            return _fade((d-.80+.35*_fade((v-.64)*3))*16)
        line = .65+.055*sin(6*v)-.08*_fade((v-.83)*6)
        belly = _fade(.46+(d-line)*6)
        if pattern in ("sable","striped","spotted"):
            chest=_fade((v-.84)*8)*_fade((d-.12)*4)
            belly=max(belly,chest)
        return p*(1-belly) + belly*(.13 if pattern in ("solid","wool") else .67)
    if role == "tail":
        if pattern == "striped" or (pattern=="spotted" and species in ("lynx","leopard")):
            ring = _fade(.13+2.4*cos(v*47 + .56*cos(8*v+d*4)))
            return -max(.87*ring,_fade((v-.94)*23))
        if pattern == "solid": return -.1*v
        tip = _fade((v-.74)*9)
        if species=="fox" or pattern=="tuxedo":
            return .97*tip-.58*_band(v-.689,.045,.088)+.16*(d-.4)
        return -.76*tip+.29*(d-.54)
    if role in ("foreleg","hindleg","paw"):
        y = 0. if role=="paw" else v
        if pattern=="tuxedo": return _fade((.33-y)*16)
        if pattern=="striped":
            return -.66*_fade(.2+2*cos(27*y+1.4*d))*_band(y-.62,.27,.22)
        if pattern=="spotted" and role!="paw":
            return _spot(u,y,d,pattern,species)*_fade((y-.2)*3)
        if pattern=="sable":
            if species=="fox": return -.88*_fade((.61-y)*4)
            return .38*_fade((.64-y)*3)
        return -.08*(1-y)
    if role=="ear":
        return -(.20 if pattern=="solid" else .71)*_fade((v-.66)*3)
    if role=="ruff":
        if pattern=="tuxedo": return .96*_fade((.51-d)*9)
        return (.81 if pattern in ("sable","striped","spotted") else .11)*_fade((.39-d)*7)*_fade((.96-v)*5)
    return -.16+.26*v


def _palette(base):
    shadow = tuple(14+.105*c for c in base)
    ivory = tuple(a+.08*c for a,c in zip((226,217,205),base))
    ramp=[]
    for level in range(-8,8):
        color = shadow if level<0 else ivory
        k = abs(level)/(8 if level<0 else 7)
        pigment = [b+(t-b)*k for b,t in zip(base,color)]
        for shade in range(-8,8):
            ramp.append([c+(min(c,177)+27)*shade*.019 for c in pigment])
    return ramp


def _noise(seed):
    # Reproducible coefficients independent of global random state.
    return (((seed*seed*214013+2531011)*seed + 1376312589) >> 16 & 255)/127.5-1


@lru_cache(maxsize=48)
def _indices(species,pattern,role):
    w,h=_SIZE[role]
    pitch = 11 if role in ("mane","ruff","tail") else 5
    n=w-1
    fibers=[_noise(i+319) for i in range(n*((h-1)//pitch+2))]
    raw=bytearray()
    for j in range(h):
        v=1-j/(h-1)  # native texture loader uses flipY
        start=len(raw)+1
        raw.append(0)
        lane=(j//pitch)*n
        f=(j%pitch)/pitch
        bend=sin(9*v)+.51*sin(24*v)
        for x in range(n):
            u=x/n
            q=2*min(u,1-u)
            flow=sin(tau*u)
            i=lane+(x+round(bend*flow*2))%n
            grain=fibers[i]+(fibers[i+n]-fibers[i])*f
            barb=_noise(j*n+x+2297)
            sweep=sin(31*q+7*v)+.5*cos(59*q-21*v)
            d=q+.012*sweep+.015*grain
            t=v+.003*grain+.002*sweep
            p=_pigment(species,pattern,role,u,t,d)
            if pattern=="roan" and role=="body":
                p+=.63*_fade((grain-.28)*3)
            tone=grain*3.2+barb*1.65+sweep*.90
            if role in ("mane","ruff","tail"):
                tone+=1.5*sin(28*tau*u+3*bend*flow)
            a=max(0,min(15,8+round((8 if p<0 else 7)*p)))
            b=max(0,min(15,8+round(tone)))
            raw.append(16*a+b)
        raw.append(raw[start])  # identical columns at the angular seam
    return bytes(raw)


@lru_cache(maxsize=64)
def _map(species,pattern,role,color):
    return _indexed_texture(*_SIZE[role],_palette(bytes.fromhex(color[1:])),_indices(species,pattern,role))


def paint(p):
    """Only recognized animal recipes own generated fur paint."""
    group=p.get('group')
    if not isinstance(group,str) or not group.startswith('Fauna '):return {}
    parts=group.split()
    if len(parts)!=4:return {}
    _,species,pattern,role=parts
    if species not in _SPECIES or pattern not in _PATTERNS or role not in _SIZE:return {}
    color=p.get("color")
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):return {}
    result=_map(species,pattern,role,color).copy()
    result["uvPaintOffset"]=[0,0]
    return result
