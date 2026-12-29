import importlib.util
import pathlib
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent


def script(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


find = script("find", "skills/a2a-find-skills/scripts/find.py")
srt = script("srt", "skills/a2a-subtitle-checker/scripts/check.py")


class Examples(unittest.TestCase):
    def test_ferry(self):
        data = (ROOT / "skills/a2a-subtitle-checker/examples/last-ferry.srt").read_text(encoding="utf8")
        result = srt.audit(data, 8000)
        self.assertCountEqual(result["issues"], [["overrun_ms", 7, 300], ["nonpositive_ms", 5, 0],
                              ["overlap_ms", 1, 2, 500], ["overlap_ms", 1, 3, 400], ["overlap_ms", 6, 7, 200]])
        self.assertFalse(srt.audit(data)["duration_checked"])
        with self.assertRaises(ValueError):
            srt.audit("not an srt")
        with self.assertRaises(ValueError):
            srt.audit(data + "\n\n" + data)

    def test_privacy_and_load(self):
        with patch.object(find, "get", return_value={"can_enter": False}) as get:
            for q in ["https://example.org", "a@example.org", "", "x" * 81]:
                with self.assertRaises(ValueError):
                    find.run(q)
            get.assert_not_called()
            with self.assertRaisesRegex(ValueError, "busy"):
                find.run("SRT")
            get.assert_called_once_with("/v1/load")

    def test_separate_sources(self):
        result = {"items": [{"title": "community"}], "catalog": {"items": [{"name": "external"}]}}
        with patch.object(find, "get", side_effect=[{"can_enter": True}, result]) as get:
            data = find.run("字幕 C++")
            self.assertEqual(data["community"][0]["title"], "community")
            self.assertEqual(data["github"][0]["name"], "external")
            self.assertIn("%2B%2B", get.call_args.args[0])

if __name__ == "__main__":
    unittest.main()
