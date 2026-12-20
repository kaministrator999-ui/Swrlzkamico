"""Shape the native HD sweeps in place, before costume and stature transforms."""
from math import cos, sin, tau, exp, hypot

# Stations in mm (height, outward distance from shoulder, depth, radii).
# Reuse the 21 existing arm rings. Reserve close rings around the bend, away
# from the long, smooth bones. UV v=.40 follows the crease and .60 the belly.
_ARM = (
    (1069,93,  0,35,39), (1090,89, -4,36,40), (1115,84, -9,36,41),
    (1139,80,-14,35,40), (1161,76,-18,32,38), (1179,73,-21,29,35),
    (1192,70,-22,28,34), (1200,68,-23,28,34), (1206,67,-23,28,34),
    (1212,66,-23,28,34), (1221,64,-22,29,35), (1244,57,-20,31,39),
    (1277,47,-16,35,43), (1302,39,-13,36,44), (1323,33,-10,37,43),
    (1345,27, -8,40,44), (1365,21, -6,46,49), (1389,13, -4,52,55),
    (1416, 5, -2,54,56), (1443,-9, 0,46,47), (1459,-24,0,30,32),
)


def _bell(x, radius):
    return exp(-(x / radius) ** 2)


def _arm(u, row, shoulder, side, size):
    y, x, z, w, d = row
    a = side * cos(tau*u)      # lateral in the local limb frame
    b = sin(tau*u)             # +Z anterior for both arms
    front, back = max(0., b), max(0., -b)
    h = y - 1206
    # Bend the crease across the inner arm without a raised vein.
    y += (5*a + 4*a*a) * front * _bell(h, 34)
    relief = -front**3 * (1.15*_bell(h, 13) + .74*_bell(h, 4.4))
    relief += 5.3*back**5*_bell(h+7, 16) + .96*a**6*_bell(h+4, 12)
    # Biceps belly turns medially. Posterior head and brachialis are offset.
    relief += 5.0*front**2*_bell(a+.18, .68)*_bell(y-1279, 44)
    relief += 4.7*back**2*_bell(a-.27, .76)*_bell(y-1292, 57)
    relief += 2.25*max(a, 0.)**5*_bell(y-1261, 46)
    relief -= 1.8*front*_bell(a-.67-.003*(y-1279), .22)*_bell(y-1283, 52)
    # Deltoid insertion and the planes of the rotating forearm.
    relief += 4.5*max(a, 0.)**3*_bell(y-1372, 41)
    relief -= 2.4*front*_bell(a+.69, .31)*_bell(y-1355, 38)
    relief += 4.0*front*_bell(a-.68-.003*(y-1140), .44)*_bell(y-1149, 49)
    relief += 3.0*back*_bell(a-.52, .49)*_bell(y-1117, 50)
    relief += 2.0*front*_bell(a+.43, .50)*_bell(y-1155, 35)
    return (side*(shoulder + (x + size*(w+relief)*a)/1000), y/1000,
            (z + size*(d+relief)*b)/1000)


def _rings(mesh):
    """Find the strip pitch from the U seam, ignoring any attached end caps."""
    uv = mesh['uvs']
    pitch = next(i for i in range(1, len(uv)//2) if uv[2*i] == 1) + 1
    xyz = mesh['positions']
    for start in range(0, len(uv)//2, pitch):
        if uv[2*start] != 0:
            break
        yield start*3, xyz[3*start:3*(start+pitch)]


def _profile(mesh):
    # The outward and forward extrema define a section for fitting the piping.
    for _, row in _rings(mesh):
        lo, hi = min(row[::3]), max(row[::3])
        far, near = min(row[2::3]), max(row[2::3])
        yield row[1], (hi+lo)/2, (far+near)/2, (hi-lo)/2, (near-far)/2


def _fit_piping(mesh, bracer, leg, broad):
    # Piping is a joined mesh containing multiple paths of varying pitch.
    # Each path section has one V coordinate and a duplicated U seam.
    p, uv = mesh['positions'], mesh['uvs']
    start = 0
    for end, u in enumerate(uv[::2]):
        if u != 1:
            continue
        i, j = start*3, end*3
        count = end-start
        start = end+1
        x, y, z = (sum(p[i+k:j:3])/count for k in range(3))
        if y > 1.30 or y < .10:
            continue
        sections = bracer if y > .75 else leg
        # Project a whole trim section onto the local shell. Preserve its
        # cross section, even near a tightly curved ridge or wrist taper.
        for low, high in zip(sections, sections[1:]):
            if y <= high[0]:
                break
        t = max(0., min(1., (y-low[0])/(high[0]-low[0])))
        cx, cz, w, d = (a+t*(b-a) for a,b in zip(low[1:],high[1:]))
        r = hypot((x-cx)/w, (z-cz)/d)
        offset = 1.018 / r - 1 if r else 0
        for k in range(i,j+3,3):
            p[k] += (x-cx)*offset
            # The builder deepens broad shells after this pass.
            p[k+2] = (p[k+2]+(z-cz)*offset) * (1.18 if broad else 1)


def refine_limbs(parts, width, build):
    """Only call on fresh, high-detail character parts. Leave IDs, UVs and faces intact."""
    meshes = {p['id']:p['topologyMesh'] for p in parts}
    shoulder = .202*width
    size = {'slender':1., 'athletic':1.16, 'broad':1.31}[build]
    for side, name in ((-1,'-left'), (1,'-right')):
        arm, bracer, cuff, thigh, greave, knee, trim = (
            meshes[k+name] for k in ('arm','bracer','cuff','thigh','greave','knee','piping'))
        skin = arm['positions']
        for (i, row), section in zip(_rings(arm), _ARM, strict=True):
            for k in range(i, i+len(row), 3):
                skin[k:k+3] = _arm(arm['uvs'][2*(k//3)], section, shoulder, side, size)

        # Ease the gauntlet towards the wrist. Turn the top rim back onto the
        # skin ring, retaining an independent editable piece with no hidden arm.
        fit = {'slender':.89, 'athletic':.95, 'broad':1.}[build]
        rim = cuff['positions']
        for i in range(0, len(rim), 3):
            cx = side*(shoulder+.095)
            rim[i] = cx + fit*(rim[i]-cx)
            rim[i+2] *= fit
        shell = bracer['positions']
        rows = list(_rings(bracer))
        for i, row in rows[:-2]:
            y, cx = row[1], (max(row[::3])+min(row[::3]))/2
            cz = (max(row[2::3])+min(row[2::3]))/2
            taper = .13*_bell(y-.888, .07) + (1-fit)*min(1., (y-.811)/.17)
            for k in range(i,i+len(row),3):
                shell[k] -= taper*(shell[k]-cx)
                shell[k+2] -= taper*(shell[k+2]-cz)
        span = len(rows[0][1])
        shell[-2*span:-span] = cuff['positions'][-span:]
        shell[-span:] = skin[:span]

        # A seated thigh joint and an asymmetric quadriceps sweep. Narrow the
        # medial face as the legs converge under the hip coverings.
        leg = thigh['positions']
        for i, row in _rings(thigh):
            if not i:
                continue
            if i == len(row):
                leg[i+1:i+len(row):3] = [.627]*(len(row)//3)
            for k in range(i, i+len(row), 3):
                x, y, z = leg[k:k+3]
                a = tau*thigh['uvs'][2*(k//3)]
                out, front = side*cos(a), sin(a)
                lift = .005*_bell(y-.666, .056)*_bell(out+.53,.46)*max(0.,front)
                lift += .004*_bell(y-.768,.081)*max(0.,out)**3
                leg[k] = side*max(.002, side*x+out*lift+.008*_bell(y-.883,.06)*max(0.,-out)**3)
                leg[k+2] += front*lift
        for i, row in _rings(greave):
            for k in range(i, i+len(row), 3):
                y = row[1]
                rear = max(0., -sin(tau*greave['uvs'][2*(k//3)]))
                greave['positions'][k+2] += rear**3 * (
                    .009*_bell(y-.516,.033) - .005*_bell(y-.385,.051))
        leg[:span] = greave['positions'][-span:]
        # Project onto the outer knee band where it covers the greave.
        band = list(_profile(knee))
        sections = [s for s in _profile(greave) if not band[0][0] <= s[0] <= band[-1][0]]
        sections = sorted(sections + band) + list(_profile(thigh))[1:]
        _fit_piping(trim, list(_profile(bracer))[:-1], sections, build=='broad')


def selftest():
    from native_character_v1 import build_character
    from math import isfinite
    for build in ('slender','athletic','broad'):
        choices = (build+" duelist ponytail peach lilac purple silver violet open none none average").split()
        ops = build_character(build, choices)['ops']
        meshes = {op['part']['id']:op['part']['topologyMesh'] for op in ops}
        for side in ('-left','-right'):
            arm = meshes['arm'+side]
            rows = list(_rings(arm))
            assert len(rows)==21 and len(rows[0][1])==99
            for i, row in rows:
                assert row[:3] == row[-3:]
                assert 0 <= min(arm['uvs']) <= max(arm['uvs']) <= 1
                if i:
                    assert all(a>b for a,b in zip(row[1::3],arm['positions'][i-98:i:3]))
            width = [max(r[::3])-min(r[::3]) for _,r in rows]
            depth = [max(r[2::3])-min(r[2::3]) for _,r in rows]
            assert 1.17 < width[12]/width[8] < 1.42
            assert 1.21 < depth[12]/depth[8] < 1.51
            assert width[2] > width[8] and depth[2] > depth[8]
            z = [r[8*3+2] for _,r in rows]  # u=.25
            assert 0 < (z[7]+z[9])/2-z[8] < .0025
            for lower, upper in (('bracer','arm'), ('greave','thigh')):
                assert meshes[lower+side]['positions'][-99:]==meshes[upper+side]['positions'][:99]
            assert min(abs(x) for x in meshes['thigh'+side]['positions'][::3]) >= .002
            assert all(isfinite(x) for x in meshes['piping'+side]['positions'])
        # Reflection reverses the order around the UV seam.
        for (_,left), (_,right) in zip(_rings(meshes['arm-left']), _rings(meshes['arm-right'])):
            for i in range(32):
                j = (16-i)%32
                assert abs(left[i*3]+right[j*3]) < .00002
                assert abs(left[i*3+1]-right[j*3+1]) < .00002
                assert abs(left[i*3+2]-right[j*3+2]) < .00002
    print("SWRLZ_NATIVE_LIMB_FIT_OK")


if __name__ == '__main__':
    selftest()
