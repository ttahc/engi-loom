"""Fast, portable smoke gate over fresh, synthetic DXF fixtures.

No FreeCAD, CAD GUI, model API, network, or previous evidence ZIP is needed.
This exercises the existing two scoped checkers, not general CAD equivalence.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

import ezdxf

ROOT = Path(__file__).resolve().parents[1]

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

baseline_path = ROOT / "experiments/dxf-matched-contract/run_pilot.py"
old = load_module("pinned_run_pilot", baseline_path)
extra = load_module("gate_extension", ROOT / "experiments/dxf-gate-extension/run_extension.py")

class ResearchSmoke(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="engiloom-smoke-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / "base.dxf"
        self.direct = self.root / "direct.dxf"
        old.mkfile(self.base)
        self.base_hash = old.digest(self.base)
        old.mutate(self.base, self.direct, lambda d: old.set_hole(d, 4))

    def tearDown(self):
        self.assertEqual(old.digest(self.base), self.base_hash)

    def changed(self, fn):
        out = self.root / "changed.dxf"
        old.mutate(self.direct, out, fn)
        return out

    def assert_combined(self, path, r):
        a = extra.assess(path, r)
        self.assertTrue(a["combined_pass"], a)

    def assert_extra_rejects(self, fn, field):
        a = extra.assess(self.changed(fn), 4)
        # This is intentional characterization of the pinned historical gate.
        self.assertTrue(a["old_pass"], a)
        self.assertFalse(a["combined_pass"], a)
        self.assertEqual({k for k,v in a["extra"]["checks"].items() if not v}, {field})

    def test_pinned_historical_gate(self):
        b = baseline_path.read_bytes()
        blob = hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        self.assertEqual(blob, extra.PINNED_BLOB)
        self.assertEqual(ezdxf.__version__, "1.4.5")

    def test_no_edit(self):
        self.assert_combined(self.base, 3)

    def test_radius_edit(self):
        self.assert_combined(self.direct, 4)

    def test_independent_expected_fixture(self):
        out = self.root / "expected.dxf"
        old.mkfile(out, 4)
        self.assert_combined(out, 4)

    def test_unchanged_radius_rejected(self):
        self.assertFalse(extra.assess(self.base, 4)["combined_pass"])

    def test_wrong_target_center_rejected(self):
        self.assertFalse(extra.assess(self.changed(lambda d: setattr(old.target(d).dxf,"center",(11,10,0))),4)["combined_pass"])

    def test_wrong_units_rejected(self):
        self.assertFalse(extra.assess(self.changed(lambda d: setattr(d,"units",1)),4)["combined_pass"])

    def test_title_attribute_rejected(self):
        def change(d):
            next(iter(d.modelspace().query("INSERT"))).attribs[0].dxf.text = "WRONG"
        self.assertFalse(extra.assess(self.changed(change),4)["combined_pass"])

    def test_tilted_circle(self):
        self.assert_extra_rejects(lambda d: setattr(old.target(d).dxf,"extrusion",(0,1,0)), "circle_wcs_and_normal")

    def test_wrong_version(self):
        self.assert_extra_rejects(lambda d: setattr(d,"dxfversion","AC1024"), "version")

    def test_shifted_block_base(self):
        self.assert_extra_rejects(lambda d: setattr(d.blocks["TITLEBOX"].block.dxf,"base_point",(5,0,0)), "title_base_and_world_line")

    def test_truncated_input_rejected(self):
        out = self.root / "invalid.dxf"
        out.write_bytes(b"not a DXF file\n")
        self.assertFalse(extra.assess(out,4)["combined_pass"])

    def test_stale_state_preserved(self):
        current = self.root / "current.dxf"
        old.mutate(self.base,current,old.note)
        before = old.digest(current)
        self.assertEqual(old.guarded_publish(self.direct,current,self.base_hash),"CONFLICT")
        self.assertEqual(before,old.digest(current))

if __name__ == "__main__":
    unittest.main(verbosity=2)
