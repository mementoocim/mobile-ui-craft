"""Run from the skill directory with: python -m unittest tests.test_library"""
from datetime import date
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import unittest
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_library  # noqa: E402

TODAY = date(2026, 12, 22)
GOOD = {"name": "tidy-list", "version": "2.3.3", "released": "2026-10-01", "license": "MIT", "downloads": 90210,
        "native": False, "maintained": True, "note": "", "needs": {}}


def archive(*names):
    """A package file as the registry serves it, with these paths and nothing in them."""
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as tar:
        for name in names:
            tar.addfile(tarfile.TarInfo(f"package/{name}"))
    return packed.getvalue()


def npm(name, released="2026-10-01T09:00:00.000Z", files=("index.js",), **latest):
    """The three answers that npm and React Native Directory give for one package."""
    latest = {"version": "1.2.0", "license": "MIT", "dist": {"tarball": f"https://registry.npmjs.org/{name}/-/{name}.tgz"}, **latest}
    return {
        f"https://registry.npmjs.org/{name}": {"dist-tags": {"latest": "1.2.0"}, "time": {"1.2.0": released},
                                               "versions": {"1.2.0": latest}},
        f"https://registry.npmjs.org/{name}/latest": latest,
        latest["dist"]["tarball"]: archive(*files),
        f"https://api.npmjs.org/downloads/point/last-week/{name}": {"downloads": 5120},
        f"https://reactnative.directory/api/libraries?search={name}": {"libraries": [], "total": 0},
    }


def pub(name, tags, plugin=None, **more):
    pubspec = {"version": "3.0.1", "dependencies": {"flutter": {"sdk": "flutter"}}}
    if plugin:
        pubspec["flutter"] = {"plugin": {"platforms": plugin}}
    return {
        f"https://pub.dev/api/packages/{name}": {"name": name, "latest": {
            "version": "3.0.1", "published": "2026-11-27T23:57:39.410340Z", "pubspec": pubspec}, **more},
        f"https://pub.dev/api/packages/{name}/score": {"downloadCount30Days": 43000, "tags": tags},
    }


def answering(*sites):
    """A fetch that knows these answers and nothing else."""
    known = {address: body for site in sites for address, body in site.items()}

    def fetch(address):
        if address not in known:
            raise urllib.error.HTTPError(address, 404, "Not Found", {}, None)
        body = known[address]
        return body if isinstance(body, bytes) else json.dumps(body).encode()
    return fetch


class Flags(unittest.TestCase):
    def found(self, **facts):
        return check_library.flags({**GOOD, **facts}, TODAY)

    def test_healthy_package(self):
        self.assertEqual(self.found(), [])

    def test_old_release(self):
        self.assertIn("last release 2021-06-08", " ".join(self.found(released="2021-06-08")))
        self.assertEqual(self.found(released="2025-07-01"), [])      # 17 months and three weeks

    def test_license_that_needs_a_question(self):
        self.assertIn("GPL-3.0: ask the owner first", self.found(license="GPL-3.0"))
        self.assertIn("no license stated: ask the owner first", self.found(license=""))
        self.assertIn("UNLICENSED: ask the owner first", self.found(license="UNLICENSED"))

    def test_licenses_joined_by_and_or(self):
        self.assertEqual(self.found(license="MIT AND Apache-2.0 AND BSD-3-Clause"), [])
        self.assertEqual(self.found(license="(MIT OR GPL-3.0)"), [])
        self.assertIn("MIT AND CC-BY-NC-4.0: ask the owner first", self.found(license="MIT AND CC-BY-NC-4.0"))
        self.assertEqual(len(self.found(license="(MIT OR ISC) AND CC-BY-NC-4.0")), 1)

    def test_native_code(self):
        self.assertIn("has native code: the team needs a new app build", self.found(native=True))

    def test_native_code_that_comes_with_it(self):
        found = self.found(needs={"react-native-svg": True, "clsx": False})
        self.assertEqual(found, ["needs react-native-svg, which has native code: the team needs a new app build unless the app already has it"])
        both = self.found(native=True, needs={"react-native-svg": True, "skia": True})
        self.assertEqual(both, ["has native code: the team needs a new app build", "also needs react-native-svg, skia, with native code of their own"])

    def test_abandoned(self):
        self.assertIn("no longer maintained: moved to one package per family",
                      self.found(maintained=False, note="moved to one package per family"))


class Npm(unittest.TestCase):
    def test_facts_come_from_the_answers(self):
        facts = check_library.facts("npm", "tidy-list", answering(npm("tidy-list")))
        self.assertEqual(facts, {**GOOD, "version": "1.2.0", "downloads": 5120})

    def test_native_code_is_read_from_the_package_itself(self):
        for files, native in ((("ios/Thing.podspec",), True), (("android/build.gradle",), True), (("expo-module.config.json",), True),
                              (("example/android/build.gradle", "index.js"), False)):
            with self.subTest(files=files):
                self.assertEqual(check_library.facts("npm", "x", answering(npm("x", files=files)))["native"], native)

    def test_needs_are_the_packages_the_app_must_add(self):
        site = npm("chart", peerDependencies={"react": "*", "react-native": "*", "svg-kit": "*", "extra": "*"},
                   peerDependenciesMeta={"extra": {"optional": True}})
        facts = check_library.facts("npm", "chart", answering(site, npm("svg-kit", files=("SvgKit.podspec",))))
        self.assertEqual(facts["needs"], {"svg-kit": True})

    def test_deprecated_and_unmaintained(self):
        facts = check_library.facts("npm", "old", answering(npm("old", deprecated="Use new-one")))
        self.assertEqual((facts["maintained"], facts["note"]), (False, "Use new-one"))
        site = npm("old")
        site["https://reactnative.directory/api/libraries?search=old"] = {"libraries": [
            {"npmPkg": "old-other", "unmaintained": False}, {"npmPkg": "old", "unmaintained": True, "alternatives": ["new-one"]}]}
        facts = check_library.facts("npm", "old", answering(site))
        self.assertEqual((facts["maintained"], facts["note"]), (False, "React Native Directory suggests new-one"))

    def test_a_missing_side_answer_is_left_open(self):
        site = {address: body for address, body in npm("x").items() if "api.npmjs" not in address and not address.endswith(".tgz")}
        facts = check_library.facts("npm", "x", answering(site))
        self.assertEqual((facts["downloads"], facts["native"]), (None, None))
        self.assertIn("could not see whether it has native code: check its installation guide", check_library.flags(facts, TODAY))


class Pub(unittest.TestCase):
    def test_a_package_written_in_dart(self):
        facts = check_library.facts("pub", "chart", answering(pub("chart", ["sdk:flutter", "license:mit", "license:osi-approved"])))
        self.assertEqual(facts, {"name": "chart", "version": "3.0.1", "released": "2026-11-27", "license": "mit", "downloads": 10033,
                                 "native": False, "maintained": True, "note": "", "needs": {}})
        self.assertEqual(check_library.flags(facts, TODAY), [])

    def test_a_plugin_and_a_discontinued_one(self):
        site = pub("scan", ["license:bsd-3-clause"], {"android": {"pluginClass": "Scan"}}, isDiscontinued=True, replacedBy="scan_two")
        facts = check_library.facts("pub", "scan", answering(site))
        self.assertEqual((facts["native"], facts["maintained"], facts["note"]), (True, False, "pub.dev names scan_two"))
        dart_only = pub("scan", ["license:mit"], {"android": {"dartPluginClass": "Scan"}})
        self.assertFalse(check_library.facts("pub", "scan", answering(dart_only))["native"])

    def test_code_that_is_compiled_with_the_app_is_native_too(self):
        site = pub("zxing", ["license:mit"])
        site["https://pub.dev/api/packages/zxing"]["latest"]["pubspec"]["dependencies"]["native_toolchain_c"] = "^0.17.0"
        self.assertTrue(check_library.facts("pub", "zxing", answering(site))["native"])


class Tool(unittest.TestCase):
    def run_tool(self, *args):
        # Port 9 answers nothing, so no request leaves the computer.
        away = {**os.environ, "HTTPS_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "NO_PROXY": "", "no_proxy": ""}
        return subprocess.run([sys.executable, str(ROOT / "scripts/check_library.py"), *args], env=away,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def test_no_answer_is_not_a_pass(self):
        done = self.run_tool("npm", "react-native-svg")
        self.assertEqual(done.returncode, 3)
        self.assertIn("could not check", done.stdout)

    def test_an_unknown_name_is_said_plainly(self):
        text, missing = check_library.report("npm", ["no-such"], answering(), TODAY)
        self.assertEqual((text, missing), ("no-such: could not check. npm has no package with this name.", 1))

    def test_a_name_or_words_are_needed(self):
        self.assertEqual(self.run_tool("npm").returncode, 2)
        self.assertEqual(self.run_tool("npm", "../../etc/passwd?x=1").returncode, 2)

    def test_facts_and_flags_are_printed_without_a_score(self):
        text, missing = check_library.report("npm", ["x"], answering(npm("x", released="2020-02-02T00:00:00Z", files=("X.podspec",))), TODAY)
        self.assertEqual(missing, 0)
        self.assertEqual(text.splitlines(), [
            "x 1.2.0", "  License        MIT", "  Last release   2020-02-02", "  Downloads      5,120 a week", "  Native code    yes",
            "  Look at        last release 2020-02-02, more than 18 months ago",
            "  Look at        has native code: the team needs a new app build"])

    def test_words_find_names(self):
        site = {"https://reactnative.directory/api/libraries?search=bar+code&limit=5": {"libraries": [{"npmPkg": "a"}, {"npmPkg": "b"}]},
                "https://pub.dev/api/search?q=bar+code": {"packages": [{"package": str(i)} for i in range(9)]}}
        self.assertEqual(check_library.find("npm", "bar code", answering(site)), ["a", "b"])
        self.assertEqual(check_library.find("pub", "bar code", answering(site)), ["0", "1", "2", "3", "4"])


if __name__ == "__main__":
    unittest.main()
