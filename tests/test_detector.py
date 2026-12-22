"""Run from the skill directory with: python -m unittest discover -s tests"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "detect_mobile.py"


def detect(files, *extra):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in files.items():
            path = Path(tmp) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, str(SCRIPT), tmp, *extra],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        return json.loads(done.stdout) if done.returncode == 0 else done


class Detector(unittest.TestCase):
    def check(self, files, stacks, targets, minimums=None):
        found = detect(files)
        self.assertEqual(set(found["stack_evidence"]), set(stacks))
        self.assertEqual(set(found["target_evidence"]), set(targets))
        if minimums is not None:
            self.assertEqual({k: sorted(v) for k, v in found["declared_minimums"].items()}, minimums)
        return found

    def test_compose(self):
        self.check({"app/build.gradle.kts": "android { defaultConfig { minSdk = 26 } }",
                    "app/src/main/java/Home.kt": "import androidx.compose.runtime.*\n@Composable fun Home() {}"},
                   ["Compose"], ["Android"], {"Android minSdk": ["26"]})

    def test_android_views_with_groovy_and_catalog(self):
        self.check({"app/build.gradle": "android {\n  minSdkVersion 24\n}",
                    "gradle/libs.versions.toml": '[versions]\nminSdk = "24"',
                    "app/src/main/res/layout/home.xml": "<LinearLayout/>"},
                   ["Android Views"], ["Android"], {"Android minSdk": ["24"]})

    def test_swift_package_declares_ios(self):
        self.check({"Package.swift": "let package = Package(platforms: [.iOS(.v17)])",
                    "Sources/Home.swift": "import SwiftUI"},
                   ["SwiftUI"], ["iOS"], {"iOS": ["17"]})

    def test_macos_package_is_not_ios(self):
        self.check({"Package.swift": "let package = Package(platforms: [.macOS(.v14)])",
                    "Sources/Home.swift": "import SwiftUI"}, ["SwiftUI"], [])

    def test_uikit_project_with_two_minimums(self):
        found = self.check({"App.xcodeproj/project.pbxproj":
                            "SDKROOT = iphoneos; IPHONEOS_DEPLOYMENT_TARGET = 15.0; IPHONEOS_DEPLOYMENT_TARGET = 16.4;",
                            "Home.swift": "import UIKit"}, ["UIKit"], ["iOS"], {"iOS": ["15.0", "16.4"]})
        self.assertTrue(any("Several minimum" in w for w in found["warnings"]))

    def test_expo_builds_both_phones_by_default(self):
        files = {"app.json": '{"expo": {"name": "x"}}',
                 "package.json": '{"dependencies": {"expo": "~54.0.0", "react-native": "0.81.0"}}'}
        self.check(files, ["Expo", "React Native"], ["Android", "iOS"])
        files["app.json"] = '{"expo": {"platforms": ["ios"]}}'
        self.check(files, ["Expo", "React Native"], ["iOS"])

    def test_flutter(self):
        found = self.check({"pubspec.yaml": 'environment:\n  flutter: ">=3.24.0"\ndependencies:\n  flutter:\n    sdk: flutter',
                            "lib/home.dart": "import 'package:flutter/material.dart';"}, ["Flutter"], [])
        self.assertEqual(found["declared_ranges"]["pubspec.yaml"]["flutter"], ">=3.24.0")

    def test_compose_multiplatform(self):
        self.check({"shared/build.gradle.kts":
                    'plugins { kotlin("multiplatform"); id("org.jetbrains.compose") }\nkotlin { androidTarget(); iosArm64() }'},
                   ["Kotlin Multiplatform", "Compose Multiplatform"], ["Android", "iOS"])

    def test_ionic_points_at_the_web_source(self):
        found = self.check({"package.json": '{"dependencies": {"@capacitor/core": "^7.0.0", "@capacitor/ios": "7", "@ionic/vue": "^8.0.0"}}',
                            "android/app/src/main/AndroidManifest.xml": "<manifest/>",
                            "src/Home.vue": "<script>import { IonPage } from '@ionic/vue'</script>"},
                           ["Capacitor", "Ionic"], ["Android", "iOS"])
        self.assertTrue(any("WebView" in w for w in found["warnings"]))

    def test_nativescript_and_maui(self):
        self.check({"package.json": '{"dependencies": {"@nativescript/core": "~8.8.0"}, "devDependencies": {"@nativescript/ios": "8.8.0"}}'},
                   ["NativeScript"], ["iOS"])
        self.check({"App.csproj": "<UseMaui>true</UseMaui><TargetFrameworks>net9.0-android;net9.0-ios</TargetFrameworks>"},
                   [".NET MAUI"], ["Android", "iOS"])

    def test_plain_web_app_has_no_mobile_evidence(self):
        found = self.check({"package.json": '{"dependencies": {"react": "^19.0.0"}}',
                            "src/App.tsx": "import React from 'react'"}, [], [])
        self.assertTrue(found["warnings"])

    def test_dependencies_are_skipped_and_bad_json_is_reported(self):
        found = self.check({"node_modules/x/package.json": '{"dependencies": {"expo": "1"}}', "package.json": "{oops"}, [], [])
        self.assertTrue(any("Unreadable" in w for w in found["warnings"]))

    def test_screen_option(self):
        files = {"Home.kt": "import androidx.compose.ui.Modifier", "Old.java": "setContentView(1)"}
        self.assertEqual(detect(files, "--screen", "Home.kt")["screen_signals"], ["Compose"])
        self.assertNotEqual(detect(files, "--screen", "../outside.kt").returncode, 0)


if __name__ == "__main__":
    unittest.main()
