"""Chest map regressions, including legacy ownership and scoped edits."""
import base64
import hashlib
import unittest
import zlib

from native_authoring_v1 import apply, finish_materials
from native_detail_v1 import fine_paint, reference_finishes
from native_revision_v1 import scoped_edit
from swrlz_native_geometry import document, lathe


def pixels(p):
    data=base64.b64decode(p["uvPaintPNG"].split(",")[1])
    return zlib.decompress(data.split(b"IDAT",1)[1])


def torso(layer=True,crop=False):
    p=dict(id="torso-cuirass",group="Costume",material="metal",color="#323F54")
    style=dict(motif="celestial",relief="bold",finish="brushed",
               palette={"inset":"#546883"} if layer else {})
    rows=[p]
    if crop:rows.append(dict(id="abdomen",group="Fine Anatomy",material="matte"))
    reference_finishes(rows,style,"#D5AB6A")
    return dict(p,**fine_paint(p))


class InlayTests(unittest.TestCase):
    def test_old_maps(self):
        # Uncompressed scanlines from 5cd38fb5. A legacy or non-torso map
        # must not pick up this resolution change when the user recolors it.
        for key,recipe,digest in (
            ("torso-cuirass","Layer celestial Bb #D5AB6A #546883","da8b5668452916f5bed40c4e9117251f32093114fd1fedc3e7402b2f9f804ba4"),
            ("torso-cuirass","Layer celestial BbC #D5AB6A #546883","76283c30ad6c46be344d4dd4056a6ad2faa99c5ce58a1c3d15656d395c72d8c5"),
            ("torso-cuirass","Surface geometric weathered bold #D5AB6A 8648bd","35f51686256bd03e14f97b8cfbb8546f3b0d601e41c63b7b82b83fb8ad320534"),
            ("bracer-right","Layer celestial Bb #D5AB6A #546883","4aa2237059f1fe4dcb42ce98faf91e3c294b66785e381d9e29ca6ac263463d8b")):
            item=dict(id=key,color="#323F54",material="metal",group="Fine Reference "+recipe)
            self.assertEqual(hashlib.sha256(pixels(fine_paint(item))).hexdigest(),digest)

    def test_curved_trim(self):
        for layer in (True,False):
            for crop in (True,False):
                with self.subTest(layer=layer,crop=crop):
                    item=torso(layer,crop)
                    w,h=item["uvPaintSourceW"],item["uvPaintSourceH"]
                    self.assertEqual((w,h),(513,181 if crop else 301))
                    self.assertLessEqual(len(item["group"]),64)
                    self.assertLess(item["uvPaintSourceBytes"],85000)
                    raw=pixels(item)
                    rows=[raw[i+1:i+w+1] for i in range(0,len(raw),w+1)]
                    self.assertTrue(all(row[0]==row[-1] for row in rows))
                    coverage=[index//32 for row in rows for index in row if 32<=index<160]
                    self.assertEqual(set(coverage),{1,2,3,4})
                    self.assertGreater(sum(k<4 for k in coverage),.25*len(coverage))
                    if layer and not crop:self.assertLess(sum(coverage)/4,.06*w*h)
                    self.assertIsNone(fine_paint(dict(item,id="bracer-left")))

    def test_scoped_repaint(self):
        profile=[(0,.15),(.15,.135),(.35,.18)]
        parts=[lathe(key,key,"Armor",profile,"#323F54","metal")
               for key in ("torso-cuirass","bracer-left","bracer-right","neck-liner","face")]
        parts[0].update(torso())
        doc=document("Fitted armor",parts)
        finish_materials(doc)
        for prompt,i in (("Make the breastplate teal",0),("Make the left bracer red",1)):
            program,clarify=scoped_edit(prompt,doc,{"family":"authored"})
            self.assertIsNone(clarify)
            new=apply(program,doc)[0]
            finish_materials(new,doc)
            self.assertEqual([j for j,p in enumerate(new["parts"]) if p!=parts[j]],[i])
            self.assertNotEqual(new["parts"][i]["uvPaintPNG"],parts[i]["uvPaintPNG"])
            self.assertEqual(new["parts"][i]["topologyMesh"],parts[i]["topologyMesh"])
        parts[0]["uvPaintPNG"]="hand-painted"
        self.assertIsNone(scoped_edit("Make the breastplate teal",doc,{"family":"authored"})[0])
