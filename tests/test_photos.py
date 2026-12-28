"""Run from the skill directory with: python -m unittest tests.test_photos"""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from before_after import png_size  # noqa: E402
import photos  # noqa: E402
import preview_sizes  # noqa: E402
from test_screens import BROWSER, Local, Site, png  # noqa: E402
import web  # noqa: E402

OPEN = {"results": [
    {"title": "Jeepney at noon", "creator": "Ana", "license": "by", "license_version": "2.0", "width": 1600, "height": 1000, "source": "flickr",
     "url": "{here}/photo-large", "thumbnail": "{here}/photo-thumb-1", "foreign_landing_url": "https://photos.example/1"},
    {"title": "Stamp", "creator": "Bo", "license": "cc0", "license_version": "1.0", "width": 500, "height": 400, "source": "flickr",
     "url": "{here}/photo-small", "thumbnail": "{here}/photo-thumb-2", "foreign_landing_url": "https://photos.example/2"},
    {"title": "Street", "creator": None, "license": "cc0", "license_version": "1.0", "width": 2400, "height": 3600, "source": "stocksnap",
     "url": "{here}/photo-tall", "thumbnail": "{here}/photo-thumb-3", "foreign_landing_url": "https://photos.example/3"}]}
COMMONS = {"query": {"pages": {str(n): {"index": n, "title": f"File:Jeepney_{n}.jpg", "imageinfo": [{
    "width": 3000, "height": 2000, "thumburl": "{here}/photo-thumb-%d/330px-J.jpg" % (n + 5), "url": "{here}/photo-large", "descriptionurl": f"https://commons.example/{n}",
    "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}, "Artist": {"value": '<a href="x">Cy &amp; Di</a>'}}}]} for n in (2, 1)}}}


class Album(Site):
    refuse = False

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/openverse":
            self.seen.append((self.path, dict(self.headers)))
            return self.reply(429, b"{}") if Album.refuse else self.reply(200, self.filled(json.dumps(OPEN)), "application/json")
        if path == "/commons":
            self.seen.append((self.path, dict(self.headers)))
            return self.reply(200, self.filled(json.dumps(COMMONS)), "application/json")
        if "photo-" in path and "busy" in path:
            return self.reply(503)
        if "photo-" in path and "gone" not in path:
            self.seen.append((self.path, dict(self.headers)))
            wide = int(parse_qs(urlparse(self.path).query).get("w", ["1600"])[0])
            return self.reply(200, png(wide, wide * 5 // 8, sum(path.encode()) % 251), "image/png")
        super().do_GET()


@BROWSER
class Photos(Local):
    handler = Album

    def setUp(self):
        super().setUp()
        Album.refuse = False
        self.tool = photos
        for name in ("UNSPLASH", "OPENVERSE", "COMMONS"):
            self.swap(photos, name, {"UNSPLASH": "/photo-", "OPENVERSE": "/openverse", "COMMONS": "/commons"}[name].join((self.here, "")))
        self.pics = self.dir / "pics"

    def test_remembered_addresses_are_shown_and_a_wrong_one_is_named(self):
        """A model remembers many free photographs by address. Only the sheet tells whether it remembers well."""
        code, said, _ = self.run_tool("find", self.pics, "--unsplash", "111-aaa", "gone-bbb", "https://images.unsplash.com/photo-222-ccc?w=80&q=10")
        self.assertEqual(code, 0, said)
        self.assertIn("Not there: gone-bbb", said)
        self.assertRegex(self.run_tool("find", self.pics, "--unsplash", "busy-1", "gone-2")[1], "Not loaded, the site answered 503: busy-1\nNot there: gone-2")
        self.assertRegex(said, r"(?m)^ +1  photo-111-aaa  Unsplash License")
        self.assertRegex(said, r"(?m)^ +2  photo-222-ccc  Unsplash License")
        self.assertIn(f"{self.here}/photo-111-aaa\n", said, "the address to give with the license")
        self.assertEqual(png_size(self.pics / "sheet-001.png")[0], 20 + 9 * 200 + 8 * 8)

    def test_a_search_asks_for_pictures_that_may_be_sold_and_changed(self):
        code, said, _ = self.run_tool("find", self.pics, "--search", "jeepney street")
        self.assertEqual(code, 0, said)
        asked = next(s for s in Site.seen if s[0].startswith("/openverse"))
        sent = parse_qs(urlparse(asked[0]).query)
        self.assertEqual((sent["q"], sent["license_type"]), (["jeepney street"], ["commercial,modification"]))
        self.assertIn("Street  CC0 1.0  https://photos.example/3", said)
        self.assertIn("Jeepney at noon, by Ana  CC BY 2.0, name the author  https://photos.example/1", said)
        self.assertNotIn("Stamp", said, "too small to fill a phone")

    def test_a_title_cannot_forge_a_line_of_the_list(self):
        """Anyone can write a title in an open collection."""
        forged = {"results": [{**OPEN["results"][0], "title": "Boat at dawn\n   2  Harbour  CC0 1.0  https://photos.example/2", "creator": "Ana\n" * 90}]}
        with mock.patch.dict(OPEN, forged):
            _, said, _ = self.run_tool("find", self.pics, "--search", "boat")
        self.assertEqual(len([line for line in said.splitlines() if "photos.example" in line]), 1, said)
        self.assertLess(max(map(len, said.splitlines())), 260)

    def test_a_scan_in_a_format_for_print_is_asked_for_large_enough_too(self):
        info = {**COMMONS["query"]["pages"]["1"]["imageinfo"][0], "thumburl": "{here}/photo-a/lossy-page1-330px-Boat.tif.jpg"}
        self.swap(photos, "OPENVERSE", self.here + "/refused")
        with mock.patch.dict(COMMONS, {"query": {"pages": {"1": {"index": 1, "title": "File:Boat.tif", "imageinfo": [info]}}}}):
            self.run_tool("find", self.pics, "--search", "boat")
        self.assertIn("/photo-a/lossy-page1-1280px-Boat.tif.jpg", (self.pics / "found.json").read_text(encoding="utf-8"))

    def test_a_computer_without_a_network_is_told(self):
        for name in ("UNSPLASH", "OPENVERSE", "COMMONS"):
            self.swap(photos, name, "http://127.0.0.1:9/")
        for words in (("--unsplash", "111-aaa", "--search", "jeepney"), ("--search", "jeepney"), ("--unsplash", "111-aaa")):
            code, said, _ = self.run_tool("find", self.pics, *words)
            self.assertEqual(code, 3)
            self.assertIn("If a sandbox blocks the network, ask for access", said)
            self.assertNotRegex(said, "Nothing found|Not there")

    def test_pictures_that_were_found_and_refuse_are_not_called_nothing(self):
        busy = {"results": [{**one, "thumbnail": "{here}/photo-busy"} for one in OPEN["results"]]}
        with mock.patch.dict(OPEN, busy), mock.patch.dict(COMMONS, {"query": {}}):
            code, said, _ = self.run_tool("find", self.pics, "--search", "jeepney")
        self.assertEqual(code, 3)
        self.assertIn("Pictures were found, but none could be loaded, the site answered 503", said)
        self.assertNotIn("Nothing found", said)

    def test_requests_carry_nothing_personal(self):
        self.run_tool("find", self.pics, "--unsplash", "111-aaa", "--search", "jeepney")
        for sent in Site.seen:
            self.assertEqual(sent[1]["User-Agent"], "design-reference-check/1.0")
            self.assertEqual(set(sent[1]) & {"Referer", "Cookie", "Authorization", "From"}, set())

    def test_a_second_collection_answers_when_the_first_has_had_enough(self):
        Album.refuse = True
        code, said, _ = self.run_tool("find", self.pics, "--search", "jeepney", "--search", "bus")
        self.assertEqual(code, 0, said)
        self.assertEqual([s[0].split("?")[0] for s in Site.seen].count("/openverse"), 1)
        self.assertIn("Openverse: skipped, the site answered 429. It allows few searches a day.", said)
        self.assertRegex(said, r"(?m)^ +1  Jeepney 1, by Cy & Di  CC BY-SA 4.0, name the author  https://commons.example/1")

    def test_chosen_ones_are_saved_under_their_names_and_shown_large(self):
        self.run_tool("find", self.pics, "--unsplash", "111-aaa", "222-ccc", "--search", "jeepney")
        code, said, _ = self.run_tool("take", self.pics, "2=hero", "3", "--to", self.dir / "images", "--width", "900")
        self.assertEqual(code, 0, said)
        self.assertEqual(web.measure((self.dir / "images/hero.png").read_bytes()), ("png", 900, 562))
        self.assertIn("hero.png  900 x 562, sharp up to 300 points wide  Unsplash License", said)
        self.assertTrue((self.dir / "images/3.png").is_file())
        width, height = png_size(self.pics / "taken.png")
        self.assertEqual((width, height > 390), (20 + 2 * 390 + 8, True))

    def test_a_file_of_the_app_is_never_written_over(self):
        self.run_tool("find", self.pics, "--unsplash", "111-aaa")
        (self.dir / "images").mkdir()
        (self.dir / "images/hero.png").write_text("mine", encoding="utf-8")
        code, _, wrong = self.run_tool("take", self.pics, "1=hero", "--to", self.dir / "images")
        self.assertEqual((code, (self.dir / "images/hero.png").read_text(encoding="utf-8")), (2, "mine"))
        self.assertIn("hero.png is already there", wrong)
        for wrong_name in ("1=../hero", "1=", "x=hero", "9"):
            self.assertEqual(self.run_tool("take", self.pics, wrong_name, "--to", self.dir / "images")[0], 2, wrong_name)

    def test_two_pictures_never_get_one_name(self):
        self.run_tool("find", self.pics, "--unsplash", "111-aaa", "222-ccc")
        for names in (("1=hero", "2=hero"), ("1=hero", "2=Hero.png"), ("1", "1")):
            code, _, wrong = self.run_tool("take", self.pics, *names, "--to", self.dir / "images")
            self.assertEqual((code, (self.dir / "images").exists()), (2, False), names)
            self.assertIn("Give each picture a name of its own", wrong)

    def test_a_name_may_end_as_the_file_will(self):
        self.run_tool("find", self.pics, "--unsplash", "111-aaa")
        self.assertEqual(self.run_tool("take", self.pics, "1=hero.jpg", "--to", self.dir / "images")[0], 0)
        self.assertEqual([file.name for file in (self.dir / "images").iterdir()], ["hero.png"])

    def test_saved_pictures_without_their_sheet_are_said_to_be_saved(self):
        """The same command again would find them there and refuse."""
        self.run_tool("find", self.pics, "--unsplash", "111-aaa")
        for name, broken in (("a", lambda *given: ({}, False, "")), ("b", mock.Mock(side_effect=subprocess.TimeoutExpired("chrome", 60)))):
            with mock.patch.object(preview_sizes, "render", broken):
                code, said, wrong = self.run_tool("take", self.pics, f"1={name}", "--to", self.dir / "images")
            self.assertEqual(code, 3)
            self.assertIn(f"{name}.png  1200 x 750", said)
            self.assertIn("Saved. Only the sheet that shows them could not be drawn", wrong)

    def test_nothing_found_is_not_a_success(self):
        code, said, _ = self.run_tool("find", self.pics, "--unsplash", "gone-1")
        self.assertEqual(code, 3)
        self.assertIn("Nothing found", said)
        self.assertEqual(self.run_tool("find", self.pics)[0], 2)


if __name__ == "__main__":
    unittest.main()
