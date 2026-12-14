"""Checks that src/ps_com/config.py finds the model by folder, not by file name.

Run from the folder BIP-Repos-Student:  python -m unittest discover tests
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ps_com import config  # noqa: E402


class FindModelFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_single_spp_any_name(self):
        model = self.folder / "AnyName.spp"
        model.write_bytes(b"")
        (self.folder / "AnyName.spp.bak").write_bytes(b"")
        (self.folder / ".gitkeep").write_bytes(b"")
        self.assertEqual(config.find_model_file(self.folder), model)

    def test_no_spp_gives_missing_path_in_folder(self):
        path = config.find_model_file(self.folder)
        self.assertEqual(path.parent, self.folder)
        self.assertFalse(path.is_file())

    def test_missing_folder_gives_missing_path(self):
        self.assertFalse(config.find_model_file(self.folder / "nope").is_file())

    def test_two_spp_stops(self):
        (self.folder / "a.spp").write_bytes(b"")
        (self.folder / "b.spp").write_bytes(b"")
        with self.assertRaises(RuntimeError):
            config.find_model_file(self.folder)

    def test_model_file_is_in_model_folder(self):
        self.assertEqual(config.MODEL_FILE.parent, config.MODEL_DIR)


if __name__ == "__main__":
    unittest.main()
