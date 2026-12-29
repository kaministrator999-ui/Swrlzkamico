"""Direct revisions of existing editable animals with real fitted topology."""
import copy
import unittest

import native_animal_edit_v1 as edits
from native_animal_v1 import build, controls
from native_coat_v1 import paint
from native_authoring_v1 import finish_materials
from swrlz_native_geometry import cube, document, validate


def parts(doc):
    return {p['id']:p for p in doc['parts']}


def row(p,v):
    mesh=p['topologyMesh']
    return [mesh['positions'][i*3:i*3+3] for i,t in enumerate(mesh['uvs'][1::2]) if t==v]


class AnimalEdits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model=build(controls('a fox'))
        cls.doc=document(model['name'],[op['part'] for op in model['ops']])
        for p in cls.doc['parts']:p.update(paint(p))
        cls.by=parts(cls.doc)
        validate(cls.doc)

    def revised(self,prompt):
        self.assertTrue(edits.edit_hint(prompt),prompt)
        before=copy.deepcopy(self.doc)
        doc,summary=edits.edit(prompt,self.doc)
        self.assertEqual(self.doc,before)
        self.assertIsNotNone(doc,summary)
        self.assertTrue(summary)
        if any(p['color']!=self.by[p['id']]['color'] for p in doc['parts']):
            finish_materials(doc,self.doc)
            for p in doc['parts']:
                if p['group'].startswith('Fauna '):
                    self.assertEqual(p['uvPaintPNG'],paint(p)['uvPaintPNG'])
        result=parts(doc)
        self.assertEqual(result.keys(),self.by.keys())
        for key,p in result.items():
            prior=self.by[key]
            for k in ('position','scale','rotation','material'):self.assertEqual(prior[k],p[k])
            for k in ('uvs','indices'):self.assertEqual(prior['topologyMesh'][k],p['topologyMesh'][k])
        return result

    def test_anchored_compound(self):
        result=self.revised('Make the tail 20% longer and 10% bushier and the left ear 1.2x larger but keep the coat unchanged')
        self.assertEqual({k for k in result if result[k]!=self.by[k]}, {'tail','ear-left','ear-inner-left'})
        for key,axis in [('tail',2),('ear-left',1)]:
            self.assertEqual(row(self.by[key],0),row(result[key],0))
            def extent(p):
                rings=edits._rings(p)
                return rings[1][axis]-rings[0][axis]
            self.assertAlmostEqual(extent(result[key]),extent(self.by[key])*1.2,places=5)
        def breadth(p):
            x=[v[0] for v in row(p,.5)]
            return max(x)-min(x)
        self.assertAlmostEqual(breadth(result['tail']),breadth(self.by['tail'])*1.1,places=5)

    def test_muzzle_anchor(self):
        result=self.revised('I want her snout to be 15% shorter.')
        self.assertEqual({k for k in result if result[k]!=self.by[k]},
                         {'face','mouth','nose','chin','whiskers-left','whiskers-right'})
        anchor=round(7/11,5)
        self.assertEqual(row(result['face'],anchor),row(self.by['face'],anchor))
        for k in ('face','nose','mouth','chin','whiskers-left','whiskers-right'):
            def tip(parts):return max(parts[k]['topologyMesh']['positions'][2::3])
            self.assertAlmostEqual(tip(result)-tip(self.by),-.15*(.28+.003)*.96,places=5)

    def test_feedback(self):
        for prompt in ('Make her a bit more slender','she seems thick, preferably more slender',
                       'I want the tail to be longer','the eyes should be blue',
                       'Can we make him a bit taller and more slender?'):
            with self.subTest(prompt=prompt):
                self.revised(prompt)
        for prompt in ('Should the eyes be blue?', 'blue eyes?', 'are the legs too short?',
                       'I love his green eyes', 'I think dogs are great'):
            self.assertFalse(edits.edit_hint(prompt),prompt)

    def test_both_ears(self):
        result=self.revised('Shorten both ears by 12% but leave everything else alone')
        self.assertEqual({k for k in result if result[k]!=self.by[k]},
                         {'ear-left','ear-right','ear-inner-left','ear-inner-right'})
        for side in ('left','right'):
            ear=edits._rings(result['ear-'+side])
            inner=edits._rings(result['ear-inner-'+side])
            for v,f in [(0,.15),(1,.84)]:
                self.assertAlmostEqual(inner[v][1],ear[0][1]+f*(ear[1][1]-ear[0][1]),places=4)

    def test_lift_and_lean(self):
        result=self.revised('Make it leaner and give it taller legs')
        def xyz(p):return p['topologyMesh']['positions']
        self.assertLess(max(xyz(result['body'])[::3]),max(xyz(self.by['body'])[::3]))
        rise=xyz(result['body'])[1]-xyz(self.by['body'])[1]
        self.assertGreater(rise,0)
        for k,p in result.items():
            if 'paw-' in k:self.assertEqual(p,self.by[k])
            elif 'leg-' in k:self.assertEqual(row(p,0),row(self.by[k],0))
            else:self.assertAlmostEqual(xyz(p)[1]-xyz(self.by[k])[1],rise,places=5)

    def test_tints_and_protection(self):
        result=self.revised('Give it ice blue eyes, a white coat and black front paws but keep the tail unchanged')
        self.assertEqual(result['tail'],self.by['tail'])
        for side in ('left','right'):
            for k,shade in [('iris-','ice blue'),('forepaw-','black'),('hindpaw-','white')]:
                self.assertEqual(result[k+side]['color'],edits._PALETTE[shade])
            for k in ('eye-','glint-','pupil-'):self.assertEqual(result[k+side],self.by[k+side])

    def test_pattern_groups_and_paint(self):
        doc,summary=edits.edit('Give it a silver spotted coat',self.doc)
        self.assertIsNotNone(doc,summary)
        by=parts(doc)
        for group in doc['meshGroups']:
            for k in group['members']:self.assertEqual(by[k]['group'],group['name'])
        for k,p in by.items():
            if p['group'].startswith('Fauna '):
                self.assertIn(' spotted ',p['group'])
                self.assertEqual(p['uvPaintPNG'],paint(p)['uvPaintPNG'])
                self.assertEqual(p['topologyMesh'],self.by[k]['topologyMesh'])
            else:self.assertEqual(p,self.by[k])
        self.assertIsNone(edits.edit('Give it spots',doc)[0])

    def test_protected_custom_map(self):
        doc=copy.deepcopy(self.doc)
        parts(doc)['tail']['uvPaintPNG']='custom'
        for prompt in ('white coat','give it stripes and taller legs','paint the tail blue'):
            self.assertEqual(edits.edit(prompt,doc),(None,edits.CUSTOM))
        new,reason=edits.edit('lengthen the tail',doc)
        self.assertIsNotNone(new,reason)
        self.assertEqual(parts(new)['tail']['uvPaintPNG'],'custom')

    def test_atomic_rejection(self):
        for prompt in ('make the ear bigger','make the tail longer and shorter','make the ears 400% bigger',
                       'do not make the tail longer','shorten both ears but preserve the left ear',
                       'make the tail longer and add wings','blue eyes and a red left eye','make the cat leaner'):
            with self.subTest(prompt=prompt):
                doc,reason=edits.edit(prompt,self.doc)
                self.assertIsNone(doc)
                self.assertTrue(reason)
        self.assertEqual(edits.edit('blue eyes',cube()),(None,''))
        self.assertEqual(edits.edit('add a collar',self.doc),(None,''))
        for prompt in ('red fox','a fox with a white coat','I love her white coat','keep her coat white',
                       'does she have blue eyes?', 'make a new fox with a longer tail'):
            self.assertFalse(edits.edit_hint(prompt),prompt)


if __name__=='__main__':
    unittest.main()
