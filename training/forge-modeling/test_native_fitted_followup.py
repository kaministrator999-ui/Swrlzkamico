"""Check first-build tailoring, pose overrides, and scoped continuation edits."""
import copy
import unittest

import native_character_v1 as character
from native_reference_v1 import character_controls, read_fields
from native_revision_v1 import guided_continuation


class FittedFollowup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan="athletic knight short tan silver black gold red open cape none tall".split()
        cls.style={"armor":"plate","crest":"radial","rim":"high","tassets":"tiered",
                   "shoulder":"layered","skirt":"long","relief":"bold","cape":"long"}
        program=character.build_character("An unarmed knight",cls.plan,reference_style=cls.style)
        cls.parts=[op["part"] for op in program["ops"]]
        cls.old={p["id"]:p for p in cls.parts}

    @staticmethod
    def axis(parts,name,axis):
        return next(p["topologyMesh"]["positions"][axis::3] for p in parts if p["id"]==name)

    def test_width(self):
        for width in (None,False,float('nan'),.001,1.0):
            self.assertFalse(character.fit_drape_width(self.parts,width))
        for width,direction in ((.42,1),(.22,-1)):
            parts=copy.deepcopy(self.parts)
            self.assertTrue(character.fit_drape_width(parts,width))
            after={p["id"]:p for p in parts}
            for key in ("arm-left","hand-right","knee-left","tabard","face","belt-rim"):
                self.assertEqual(after[key],self.old[key])
            for key in ("mantle-left","panel-right","binding-left"):
                def extent(source):return max(map(abs,self.axis(source,key,0)))
                self.assertGreater(direction*(extent(parts)-extent(self.parts)),0)
                self.assertEqual(self.axis(parts,key,2),self.axis(self.parts,key,2))

    def test_review_scope(self):
        doc={"parts":self.parts}
        for prompt in ("Widen the cape","The cloak is too wide","The tabard is too short","Cape needs more depth"):
            candidate=character.fit_revision(doc,{"feedback":prompt},garment_only=True)
            self.assertIsNotNone(candidate)
            character.check_fit(self.old,candidate)
            changed={p["id"] for p in candidate["parts"] if p!=self.old[p["id"]]}
            if "tabard" in prompt:
                self.assertEqual(changed,{"tabard","heraldry"})
            else:
                self.assertEqual(changed,{"mantle-left","mantle-right"})
        for prompt in ("Do not widen the cape","The shoulder is too narrow and the cloak is fine",
                       "The cape is too wide and too short","Fix the proportions"):
            self.assertIsNone(character.fit_revision(doc,{"feedback":prompt},garment_only=True))

    def test_stances(self):
        for stance in ("planted","staggered"):
            parts=copy.deepcopy(self.parts)
            character._standing_pose(parts,stance,1.09)
            for key in ("boot-left","boot-right"):
                self.assertEqual(self.axis(parts,key,1),self.axis(self.parts,key,1))
                self.assertNotEqual(self.axis(parts,key,0),self.axis(self.parts,key,0))
                self.assertEqual(self.axis(parts,key,2)==self.axis(self.parts,key,2),stance=="planted")
            self.assertEqual(self.axis(parts,"torso-cuirass",0),self.axis(self.parts,"torso-cuirass",0))

    def test_choices(self):
        obs=read_fields({"style":dict(self.style,frame="slender",stance="planted",sleeves="mail")},1)
        obs["observations"]=""
        plan,style=character_controls("Bare arms, neutral pose and an athletic build",obs,self.plan)
        self.assertEqual((plan[0],style["sleeves"],style["stance"]),("athletic","bare","neutral"))
        for prompt in ("Continue, refine the cape", "Continue widening the cloak", "Keep going, focus on her shoulders"):
            self.assertTrue(guided_continuation(prompt))
        for prompt in ("Continue improving the website", "Continue our story", "Continue with another new model"):
            self.assertFalse(guided_continuation(prompt))
