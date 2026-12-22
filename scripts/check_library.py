"""Look up a package before adding it: license, last release, native code and what else it needs.

Asks the npm registry, React Native Directory and pub.dev. Sends only the package name or the
search words. Prints facts and what to look at, no score. Python 3.8+, no extra package.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import io
import json
import re
import sys
import tarfile
import urllib.error
from urllib.parse import quote, quote_plus
import urllib.request

import console


OLD = timedelta(days=548)     # 18 months
FREE = {"mit", "mit-0", "apache-2.0", "apache 2.0", "bsd", "bsd-2-clause", "bsd-3-clause", "isc", "0bsd", "unlicense", "cc0-1.0", "ofl-1.1"}
NATIVE = re.compile(r"[^/]+/(ios/|android/|macos/|apple/)?([^/]+\.podspec|build\.gradle(\.kts)?|expo-module\.config\.json)$")
GIVEN = {"react", "react-native", "react-dom", "expo", "typescript", "flutter"}      # every app of that kind has them
NAMES = {"npm": r"(@[a-z0-9~-][\w.~-]*/)?[a-z0-9~-][\w.~-]*", "pub": r"[a-z_]\w*"}
SITES = {"npm": "npm", "pub": "pub.dev"}


def download(address, limit=40_000_000):
    request = urllib.request.Request(address, headers={"User-Agent": "design-reference-check/1.0"})
    with urllib.request.urlopen(request, timeout=10) as answer:
        body = answer.read(limit + 1)
    if len(body) > limit:
        raise OSError("the answer is too large")
    return body


def optional(fetch, address):
    """An answer that only adds a detail. None when it does not come."""
    try:
        body = fetch(address)
        return body if address.endswith(".tgz") else json.loads(body)
    except (OSError, ValueError):
        return None


def npm_native(latest, fetch):
    """True when the published package itself holds iOS or Android build files. None when it could not be opened."""
    body = optional(fetch, latest.get("dist", {}).get("tarball", ""))
    try:
        with tarfile.open(fileobj=io.BytesIO(body or b"")) as packed:
            return any(NATIVE.match(name) for name in packed.getnames())
    except (tarfile.TarError, EOFError, OSError):
        return None


def pub_native(pubspec):
    if {"native_toolchain_c", "code_assets", "native_assets_cli"} & set(pubspec.get("dependencies") or {}):
        return True         # it compiles C or loads a built library through a build hook
    platforms = (((pubspec.get("flutter") or {}).get("plugin") or {}).get("platforms") or {})
    return any(key in (platforms.get(system) or {}) for system in ("android", "ios") for key in ("pluginClass", "ffiPlugin", "default_package"))


def npm_facts(name, fetch):
    path = quote(name, safe="@")
    whole = json.loads(fetch(f"https://registry.npmjs.org/{path}"))
    version = whole["dist-tags"]["latest"]
    latest = whole["versions"][version]
    license_ = latest.get("license") or whole.get("license") or ""
    if isinstance(license_, dict):          # how older packages wrote it
        license_ = license_.get("type") or ""
    loose = latest.get("peerDependenciesMeta") or {}
    needs = [peer for peer in latest.get("peerDependencies") or {}
             if peer not in GIVEN and not peer.startswith(("@babel/", "@types/")) and not (loose.get(peer) or {}).get("optional")]

    def need(peer):
        found = optional(fetch, f"https://registry.npmjs.org/{quote(peer, safe='@')}/latest")
        return npm_native(found, fetch) if found else None

    with ThreadPoolExecutor(6) as pool:
        native = pool.submit(npm_native, latest, fetch)
        counted = pool.submit(optional, fetch, f"https://api.npmjs.org/downloads/point/last-week/{name}")
        listed = pool.submit(optional, fetch, f"https://reactnative.directory/api/libraries?search={quote_plus(name)}")
        needs = dict(zip(needs, pool.map(need, needs)))
    entry = next((e for e in (listed.result() or {}).get("libraries", []) if e.get("npmPkg") == name), {})
    note = latest.get("deprecated") or ""
    gone = bool(note or entry.get("unmaintained") or (entry.get("github") or {}).get("isArchived"))
    if gone and not note and entry.get("alternatives"):
        note = "React Native Directory suggests " + " or ".join(entry["alternatives"])
    return {"name": name, "version": version, "released": whole["time"][version][:10], "license": str(license_),
            "downloads": (counted.result() or {}).get("downloads"), "native": native.result(),
            "maintained": not gone, "note": str(note), "needs": needs}


def pub_facts(name, fetch):
    whole = json.loads(fetch(f"https://pub.dev/api/packages/{name}"))
    latest = whole["latest"]
    pubspec = latest["pubspec"]
    needs = [other for other, wanted in (pubspec.get("dependencies") or {}).items() if other not in GIVEN and not isinstance(wanted, dict)]

    def need(other):
        found = optional(fetch, f"https://pub.dev/api/packages/{other}")
        return pub_native(found["latest"]["pubspec"]) if found else None

    with ThreadPoolExecutor(6) as pool:
        scored = pool.submit(optional, fetch, f"https://pub.dev/api/packages/{name}/score")
        needs = dict(zip(needs, pool.map(need, needs)))
    score = scored.result() or {}
    licenses = [tag[8:] for tag in score.get("tags", []) if tag.startswith("license:") and tag[8:] not in ("fsf-libre", "osi-approved", "unknown")]
    month, gone = score.get("downloadCount30Days"), bool(whole.get("isDiscontinued"))
    return {"name": name, "version": latest["version"], "released": latest["published"][:10], "license": " AND ".join(licenses),
            "downloads": None if month is None else month * 7 // 30, "native": pub_native(pubspec), "maintained": not gone,
            "note": f"pub.dev names {whole['replacedBy']}" if gone and whole.get("replacedBy") else "", "needs": needs}


def facts(registry, name, fetch):
    """What the registries say about one package. A detail that did not come is None."""
    try:
        return {"npm": npm_facts, "pub": pub_facts}[registry](name, fetch)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LookupError(f"{SITES[registry]} has no package with this name.") from None
        raise


def free(license_):
    """True when every license that applies is one of the common free ones."""
    text = license_.strip().lower().strip("()")
    if " or " in text and " and " in text:       # a person should read a mix of both
        return False
    either = " or " in text
    return (any if either else all)(part.strip(" ()") in FREE for part in text.split(" or " if either else " and "))


def flags(facts, today):
    """What someone should look at before adding the package."""
    found = []
    if not facts["maintained"]:
        found.append("no longer maintained" + (f": {facts['note']}" if facts["note"] else ""))
    if today - date.fromisoformat(facts["released"]) > OLD:
        found.append(f"last release {facts['released']}, more than 18 months ago")
    if not free(facts["license"]):
        found.append(f"{facts['license'] or 'no license stated'}: ask the owner first")
    if facts["native"]:
        found.append("has native code: the team needs a new app build")
    elif facts["native"] is None:
        found.append("could not see whether it has native code: check its installation guide")
    native = [name for name, has in facts["needs"].items() if has]
    if native and facts["native"]:
        found.append(f"also needs {', '.join(native)}, with native code of {'its' if len(native) == 1 else 'their'} own")
    elif native:
        found.append(f"needs {', '.join(native)}, which {'has' if len(native) == 1 else 'have'} native code: "
                     f"the team needs a new app build unless the app already has {'it' if len(native) == 1 else 'them'}")
    return found


def find(registry, words, fetch):
    """The names of up to five packages for these words."""
    if registry == "npm":
        found = json.loads(fetch(f"https://reactnative.directory/api/libraries?search={quote_plus(words)}&limit=5"))
        return [entry["npmPkg"] for entry in found["libraries"]][:5]
    return [entry["package"] for entry in json.loads(fetch(f"https://pub.dev/api/search?q={quote_plus(words)}"))["packages"]][:5]


def describe(facts, today):
    downloads = "not known" if facts["downloads"] is None else f"{facts['downloads']:,} a week"
    rows = [("License", facts["license"] or "not stated"), ("Last release", facts["released"]), ("Downloads", downloads),
            ("Native code", {True: "yes", False: "no", None: "not known"}[facts["native"]])]
    if facts["needs"]:
        rows.append(("Needs", ", ".join(facts["needs"])))
    rows += [("Look at", flag) for flag in flags(facts, today)] or [("Look at", "nothing found. Read its guide for your framework's version.")]
    return "\n".join([f"{facts['name']} {facts['version']}"] + [f"  {label:<15}{value}" for label, value in rows])


def report(registry, names, fetch, today):
    """Plain text for all names, and how many could not be checked."""
    parts, missing = [], 0
    for name in names:
        try:
            parts.append(describe(facts(registry, name, fetch), today))
        except LookupError as exc:
            missing += 1
            parts.append(f"{name}: could not check. " + (str(exc) if type(exc) is LookupError else "The answer was not what it used to be."))
        except (OSError, ValueError) as exc:
            missing += 1
            parts.append(f"{name}: could not check. {SITES[registry]} did not answer: {getattr(exc, 'reason', exc)}")
    return "\n".join(parts), missing


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("registry", choices=("npm", "pub"), help="npm for React Native, Expo, Ionic and the web, pub for Flutter")
    parser.add_argument("names", nargs="*", metavar="NAME", help="Package names")
    parser.add_argument("--find", metavar="WORDS", help="Check the first five packages for these words, from React Native Directory or pub.dev")
    args = parser.parse_args()
    if bool(args.names) == bool(args.find):
        parser.error("Give package names, or --find WORDS")
    for name in args.names:
        if not re.fullmatch(NAMES[args.registry], name, re.I):
            parser.error(f"{name} is not a package name")
    names = args.names
    if args.find:
        try:
            names = find(args.registry, args.find, download)
        except (OSError, ValueError, LookupError) as exc:
            print(f"could not check. The search did not answer: {getattr(exc, 'reason', exc)}")
            return 3
        if not names:
            print("No package found for these words.")
            return 0
    text, missing = report(args.registry, names, download, date.today())
    print(text)
    return 3 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
