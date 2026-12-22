"""Report local mobile UI evidence without running project code. Python 3.8+."""
import argparse
import json
import os
from pathlib import Path
import re

SKIP = set(".git .gradle .idea .dart_tool .expo .next node_modules build dist target vendor Pods DerivedData Carthage coverage .build .swiftpm .venv venv __pycache__ .cache .kotlin .pub-cache .cxx".split())
META = set("package.json pubspec.yaml build.gradle build.gradle.kts AndroidManifest.xml project.pbxproj Podfile app.json settings.gradle.kts settings.gradle libs.versions.toml Info.plist project.yml".split())
SOURCE = set(".swift .kt .java .m .mm .xml .tsx .jsx .ts .js .dart .storyboard .xib .csproj .xaml .vue .svelte".split())
RULES = {
    "SwiftUI": (".swift", r"\bimport\s+SwiftUI\b|:\s*SwiftUI\.View\b"),
    "UIKit": (".swift .m .mm .storyboard .xib", r"\bimport\s+UIKit|UIKit/|UIViewController|cocoaTouch|UIHostingController"),
    "Compose": (".kt .gradle .kts .toml", r"androidx\.compose\.|@Composable\b|\bcompose\s*=\s*true"),
    "Android Views": (".kt .java .xml", r"\b(setContentView|ViewBinding|findViewById)\b|import android\.widget\.|<androidx\.|<((Linear|Relative|Frame|Constraint)Layout|TextView|Button|ScrollView|layout)\b"),
    "React Native": (".js .jsx .ts .tsx", r"""(?:from\s*|require\(\s*)['"]react-native['"]"""),
    "Expo": (".js .jsx .ts .tsx", r"""(?:from\s*|require\(\s*)['"]expo(?:-router)?['"]"""),
    "Capacitor": (".ts .js .jsx .tsx .vue .svelte", r"""(?:from\s*|require\(\s*)['"]@capacitor/"""),
    "Ionic": (".ts .js .jsx .tsx .vue .svelte", r"""(?:from\s*|require\(\s*)['"]@ionic/"""),
    "NativeScript": (".ts .js .vue .svelte .xml", r"""['"]@nativescript/core|nativescript\.org/tns"""),
    ".NET MAUI": (".csproj .xaml", r"<UseMaui>\s*true|dotnet/2021/maui"),
    "Flutter": (".dart", r"package:flutter/"),
    "Compose Multiplatform": (".kts .gradle .toml", r"org\.jetbrains\.compose\b|compose\.multiplatform"),
    "Kotlin Multiplatform": (".kts .gradle .toml", r"kotlin\(.multiplatform.|org\.jetbrains\.kotlin\.multiplatform|kotlin-multiplatform"),
}
PACKAGES = {"react-native":"React Native","expo":"Expo","@capacitor/core":"Capacitor","@ionic/react":"Ionic","@ionic/vue":"Ionic","@ionic/angular":"Ionic","@nativescript/core":"NativeScript","cordova-android":"Cordova","cordova-ios":"Cordova"}
SHARED = ("React Native","Flutter","Expo","Kotlin Multiplatform","Compose Multiplatform","Capacitor","Ionic","Cordova","NativeScript",".NET MAUI")
WEBVIEW = ("Capacitor","Ionic","Cordova")
# Declared minimum OS. A variable or build setting can still override it.
MINIMUMS = (
    ("Android minSdk", (".gradle",".kts"), r"\bminSdk(?:Version)?\s*(?:=|\(|\s)\s*(\d{2})\b"),
    ("Android minSdk", (".toml",), r"(?mi)^\s*(?:android-?)?min-?sdk\s*=\s*[\"'](\d{2})[\"']"),
    ("iOS", (".pbxproj",), r"IPHONEOS_DEPLOYMENT_TARGET\s*=\s*([\d.]+)"),
    ("iOS", (".swift",), r"\.iOS\(\s*\.v(\d+(?:_\d+)?)\s*\)|\.iOS\(\s*\"([\d.]+)\""),
    ("iOS", ("Podfile",), r"platform\s*:ios\s*,\s*['\"]([\d.]+)"),
)
def linked(p):
    return p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()) or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)

def inspect(root, screen=None, limit=3500):
    evidence, targets, versions, minimums, warnings = {}, {}, {}, {}, []
    files, skipped = [], 0
    if screen:
        screen = (root / screen).resolve()
        if root not in screen.parents or not screen.is_file() or screen.suffix not in SOURCE:
            raise ValueError("--screen must be a UI source file inside the selected module")
    def warn(_):
        if len(warnings)<5:
            warnings.append("Some paths could not be inspected")
    for directory, dirs, names in os.walk(root, onerror=warn):
        folder = Path(directory)
        keep = []
        for d in sorted(dirs):
            try:
                if d not in SKIP and not d.startswith(".") and not linked(folder / d):
                    keep.append(d)
            except OSError as exc:
                warn(exc)
        dirs[:] = keep
        for n in sorted(names):
            p = folder / n
            if n in META or (p.suffix in SOURCE and not n.endswith((".min.js", ".d.ts"))):
                files.append(p)
        if len(files)>30000:
            warnings.append("Large tree. Re-run on the owning app module.")
            break
    if screen and screen not in files:
        files.append(screen)
    files.sort(key=lambda p: (p != screen, p.name not in META, len(p.parts), str(p)))
    if len(files)>limit:
        warnings.append("Scan capped. Re-run in the target module.")
    for p in files[:limit]:
        rel = p.relative_to(root).as_posix()
        try:
            if linked(p) or not p.is_file():
                continue
            with p.open("rb") as f:
                blob=f.read(512*1024+1)
            if len(blob)>512*1024:
                skipped+=1
            s=blob[:512*1024].decode("utf-8-sig","replace")
        except OSError as exc:
            warn(exc)
            continue
        def record(data, label):
            paths=data.setdefault(label, [])
            if len(paths)<4 and rel not in paths:
                paths.append(rel)
        if p.name=="app.json":
            try:
                app=json.loads(s)
                cfg=app.get("expo") if isinstance(app,dict) else None
                if isinstance(cfg,dict):
                    record(evidence,"Expo")
                    platforms=cfg.get("platforms")
                    # Expo builds for both phones when the list is omitted.
                    for key,label in (("android","Android"),("ios","iOS")):
                        if not isinstance(platforms,list) or key in platforms:
                            record(targets,label)
            except ValueError:
                warnings.append("Unreadable manifest: "+rel)
        if p.name=="package.json":
            try:
                meta=json.loads(s)
                deps={**meta.get("devDependencies",{}),**meta.get("dependencies",{})}
            except (ValueError,TypeError,AttributeError):
                warnings.append("Unreadable manifest: "+rel)
                continue
            for key,label in (("@capacitor/android","Android"),("cordova-android","Android"),("@nativescript/android","Android"),("@capacitor/ios","iOS"),("cordova-ios","iOS"),("@nativescript/ios","iOS")):
                if key in deps:
                    record(targets,label)
            for key,label in PACKAGES.items():
                if key in deps:
                    record(evidence,label)
            for key in ("react-native","expo","@expo/ui","react-native-reanimated","react-native-gesture-handler","react-native-skia","@shopify/react-native-skia","nativewind","tamagui","@capacitor/core","@ionic/react","@ionic/vue","@ionic/angular","@nativescript/core"):
                ver=deps.get(key)
                if isinstance(ver,str) and re.fullmatch(r"[~^<>=*0-9.a-zA-Z +|-]{1,50}",ver):
                    versions.setdefault(rel,{})[key]=ver
        if p.name=="pubspec.yaml" and re.search(r"(?m)^\s*sdk:\s*flutter\b",s):
            record(evidence,"Flutter")
            sdk=re.search(r"(?m)^\s*flutter:\s*[\"']?([~^<>=.\d ]+\d)",s)
            if sdk:
                versions.setdefault(rel,{})["flutter"]=sdk.group(1).strip()
        if p.suffix==".csproj" and "<UseMaui>" in s:
            for key,label in (("-android","Android"),("-ios","iOS")):
                if key in s:
                    record(targets,label)
        for label,suffixes,pattern in MINIMUMS:
            if p.suffix in suffixes or p.name in suffixes:
                for found in re.finditer(pattern,s):
                    value=next(g for g in found.groups() if g).replace("_",".")
                    paths=minimums.setdefault(label,{}).setdefault(value,[])
                    if len(paths)<4 and rel not in paths:
                        paths.append(rel)
        if p.name=="AndroidManifest.xml" or (p.suffix in (".gradle",".kts",".toml") and re.search(r"com\.android\.(application|library)|androidTarget\s*\(|android\s*\{|libs\.plugins\.android\.",s)):
            record(targets,"Android")
        if (p.name=="project.pbxproj" and re.search(r"iphoneos|IPHONEOS_DEPLOYMENT_TARGET|iphonesimulator",s,re.I)) or (p.name=="Podfile" and re.search(r"platform\s*:ios",s)) or (p.suffix in (".gradle",".kts") and re.search(r"\bios(?:X64|Arm64|SimulatorArm64)?\s*\(",s)) or (p.suffix==".swift" and re.search(r"os\(iOS\)|\.iOS\(\s*[.\"]",s)) or (p.name=="Info.plist" and re.search(r"LSRequiresIPhoneOS|UILaunchScreen|UISupportedInterfaceOrientations",s)) or (p.name=="project.yml" and re.search(r"(?m)^\s*(?:platform|deploymentTarget):.*\biOS\b|^\s*iOS:",s)):
            record(targets,"iOS")
        for label,(suffixes,pattern) in RULES.items():
            if p.suffix in suffixes.split() and re.search(pattern,s):
                if label=="Android Views" and p.suffix==".xml" and not p.parent.name.startswith("layout"):
                    continue
                record(evidence,label)
    if skipped:
        warnings.append(f"{skipped} files sampled only through 512 KiB")
    if not targets:
        warnings.append("No confirmed platform manifest. Inspect build settings and requested scope.")
    if any(k in evidence for k in SHARED):
        warnings.append("Check shared code and platform overrides. Native hosts may be wrappers.")
    if any(k in evidence for k in WEBVIEW):
        warnings.append("Screens render in a WebView. Edit the web source, not the generated native host.")
    if any(len(v)>1 for v in minimums.values()):
        warnings.append("Several minimum OS versions declared. Use the one on the target that owns the screen.")
    selected=[k for k,paths in evidence.items() if screen and screen.relative_to(root).as_posix() in paths]
    return dict(target_evidence=targets,stack_evidence=evidence,screen_signals=selected,declared_ranges=versions,declared_minimums=minimums,warnings=warnings)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path,nargs="?",default=Path.cwd())
    cli.add_argument("--screen",type=Path)
    a=cli.parse_args()
    if not a.root.is_dir():
        cli.error("Select an existing app directory")
    try:
        print(json.dumps(inspect(a.root.resolve(),a.screen),indent=2))
    except ValueError as err:
        cli.error(str(err))
