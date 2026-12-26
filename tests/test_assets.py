"""Image inventory and fidelity regressions using small generated fixtures."""
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from PIL import Image, ImageChops
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import assets


class AssetTests(unittest.TestCase):
    def test_reference_inventory_includes_encoded_and_dynamic_paths(self):
        paths = [PurePosixPath(p) for p in ("img/photo one.png", "img/shared.jpg",
                 "old/shared.jpg", "img/slide-02.png", "img/unused.png")]
        texts = {"index.html": '<img src="/portfolio/img/photo%20one.png"><img src="img/shared.jpg">'}
        with patch.object(assets, "DYNAMIC", {"img/slide-02.png"}):
            used, unused = assets.image_inventory(paths, texts)
        self.assertEqual(used, {"img/photo one.png", "img/shared.jpg", "old/shared.jpg", "img/slide-02.png"})
        self.assertEqual(unused, {"img/unused.png"})

    def test_dynamic_missing_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Missing dynamic"):
            assets.image_inventory([], {})

    def test_rewrite_encoded_name_and_preserve_partial_names(self):
        text = '<img src="img/photo%20one.png"><a href="photo one.png">Open</a><img src="old-photo one.png">'
        self.assertEqual(assets.rewrite_filename(text, "photo one.png", "photo one.webp"),
                         '<img src="img/photo%20one.webp"><a href="photo one.webp">Open</a><img src="old-photo one.png">')

    def test_lossless_full_resolution_and_alpha(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            im = Image.new("RGBA", (500, 300))
            im.putdata([(x % 256, (x//500) % 256, 32, (x//30) % 256) for x in range(500*300)])
            im.save(root / "original.png", compress_level=0)
            result = assets.optimize_one(root, "original.png", "original.webp")
            self.assertIsNotNone(result)
            self.assertEqual(result["mode"], "lossless")
            with Image.open(root / "original.webp") as actual:
                self.assertEqual(actual.size, im.size)
                self.assertEqual(actual.convert("RGBA").tobytes(), im.tobytes())
            self.assertTrue((root / "original.png").exists())

    def test_animated_webp_preserves_frames_and_timing(self):
        source, output = BytesIO(), BytesIO()
        first = Image.new("RGBA", (32, 24), (0, 0, 0, 0))
        second = Image.new("RGBA", (32, 24), (196, 55, 27, 255))
        first.save(source, format="GIF", save_all=True, append_images=[second],
                   duration=[80, 120], loop=0, disposal=2)
        with Image.open(source) as original:
            self.assertTrue(assets.encode_animation(original, output))
            original.seek(0)
            with Image.open(output) as actual:
                self.assertTrue(assets.animation_matches(original, actual))

    def test_photo_quality_metric(self):
        a = Image.new("RGB", (32, 32), (50, 100, 200))
        b = Image.new("RGB", (32, 32), (51, 100, 200))
        self.assertGreater(assets.psnr(a, b), assets.MIN_PSNR)
        self.assertLess(assets.psnr(a, Image.new("RGB", (32, 32))), assets.MIN_PSNR)


if __name__ == "__main__":
    unittest.main()
