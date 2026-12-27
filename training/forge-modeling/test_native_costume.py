"""Run with python -m unittest test_native_costume. No images or services required."""
import unittest

import native_character_v1 as character
import native_detail_v1 as detail


class CostumeTests(unittest.TestCase):
    def test_hair_clearance(self):
        for style, hair, height, cape in (("wavy", "hair-fall", "tall", "long"),
                                          ("braided_ponytail", "hair-ponytail", "short", "short")):
            with self.subTest(hair=hair):
                slots = ("athletic knight long peach silver silver gold blue open cape none " + height).split()
                spec = dict(cape=cape, hair=style, collar="fur", armor="plate", motif="heraldic")
                program = character.build_character("Armored woman", slots, reference_style=spec)
                parts = {op["part"]["id"]: op["part"]["topologyMesh"] for op in program["ops"]}
                fabric = parts["mantle-left"]["positions"] + parts["mantle-right"]["positions"]
                top = max(fabric[1::3])
                pos, idx = parts[hair]["positions"], parts[hair]["indices"]
                corners = set()
                for i in range(0, len(idx), 3):
                    tri = idx[i:i + 3]
                    if min(pos[3*k+1] for k in tri) <= top:
                        corners.update(tri)
                self.assertTrue(corners)
                # Independent geometric check. One line in side projection
                # should separate the vertices of every intersectable face.
                def margin(slope):
                    back = min(z - y*slope for y, z in zip(fabric[1::3], fabric[2::3]))
                    return back - max(pos[k*3+2] - pos[k*3+1]*slope for k in corners)
                self.assertGreater(max(margin(j/100) for j in range(77)), .002)
                # A second fit should preserve positions, including the roots.
                before = pos.copy()
                character._drape_hair({k: {"topologyMesh": v} for k, v in parts.items()},
                                      1.09 if height == "tall" else .91)
                self.assertEqual(before, pos)

    def test_heraldic_recipes(self):
        for part in ("tabard", "panel-left", "mantle-right"):
            with self.subTest(part=part):
                p = dict(id=part, group="Fine Costume", color="#203568", material="silk")
                detail.reference_finishes([p], dict(motif="heraldic", finish="weathered",
                                          relief="bold", palette={"underlayer":"#2A1721"}), "#CE9C51")
                self.assertIn("Layer heraldic2 ", p["group"])
                current = detail.fine_paint(p)["uvPaintPNG"]
                legacy = dict(p, group=p["group"].replace("heraldic2", "heraldic"))
                self.assertNotEqual(current, detail.fine_paint(legacy)["uvPaintPNG"])
                self.assertNotEqual(current, detail.fine_paint(dict(p, color="#526127"))["uvPaintPNG"])
        # The navy void in the petal is wider than the stroke.
        self.assertGreater(detail._heraldic_stitch("panel", .47+.18*.08, .40*.408, .3), .02)
        self.assertLess(detail._heraldic_stitch("panel", .47+.18*.229, .40*.408, .3), .001)


if __name__ == "__main__":
    unittest.main()
