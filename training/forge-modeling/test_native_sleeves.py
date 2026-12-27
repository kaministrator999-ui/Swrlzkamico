"""Exercise opt-in plate underlayers, the seam and scoped repaint."""
import base64
import copy
import unittest
import zlib

import native_character_v1 as character
import native_detail_v1 as detail
from native_authoring_v1 import apply, finish_materials


def arms(**changes):
    style=dict(armor="plate",palette={"underlayer":"#394C65"})
    style.update(changes)
    slots="athletic knight short peach silver silver gold blue open cape none tall".split()
    ops=character.build_character("Knight",slots,reference_style=style)["ops"]
    return [o for o in ops if o["part"]["id"] in ("arm-left","arm-right")]


def pixels(p):
    data=base64.b64decode(p["uvPaintPNG"].split(",")[1])
    raw=zlib.decompress(data[data.index(b"IDAT")+4:])
    stride=p["uvPaintSourceW"]+1
    assert len(raw)==stride*p["uvPaintSourceH"]
    return [raw[i+1:i+stride] for i in range(0,len(raw),stride)]


class SleeveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig=arms()

    def test_opt_in_only(self):
        for setting in (dict(sleeves="bare"),dict(sleeves="unknown"),
                        dict(sleeves="mail",armor="leather")):
            self.assertEqual(arms(**setting),self.orig)

    def test_arm_pattern_and_repaint(self):
        for style,material in (("mail","metal"),("wrapped","matte")):
            with self.subTest(style=style):
                ops=arms(sleeves=style)
                for op,source in zip(ops,self.orig):
                    p=op["part"]
                    self.assertEqual(p["material"],material)
                    self.assertEqual(p["color"],"#394C65")
                    mesh=p["topologyMesh"]
                    self.assertEqual(mesh["positions"],source["part"]["topologyMesh"]["positions"])
                    levels=mesh["uvs"][1::66]
                    self.assertEqual((levels[0],levels[-1]),(0,1))
                    self.assertTrue(all(a<b for a,b in zip(levels,levels[1:])))
                    self.assertLess(levels[8]-levels[7],(levels[12]-levels[11])*.4)
                left,right=[pixels(detail.fine_paint(op["part"])) for op in ops]
                for a,b in zip(left,right):
                    self.assertEqual(a[0],a[-1])
                    self.assertEqual(b[0],b[-1])
                    self.assertEqual(a,bytes(b[(72-i)%144] for i in range(145)))
                doc=apply(dict(name="Sleeves",ops=ops),trusted_fitted=True)[0]
                finish_materials(doc)
                new=copy.deepcopy(doc)
                new["parts"][0]["color"]="#9C6F61"
                finish_materials(new,doc)
                self.assertNotEqual(new["parts"][0]["uvPaintPNG"],doc["parts"][0]["uvPaintPNG"])
                self.assertEqual(new["parts"][1],doc["parts"][1])
