"""Read-only checks for the shared app and, when available, generated TV targets."""
import argparse
import json
from pathlib import Path
import re
from xml.etree import ElementTree

APP = Path(__file__).resolve().parents[1] / "tv-app"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_config():
    package = json.loads((APP / "package.json").read_text())
    expo = json.loads((APP / "app.json").read_text())["expo"]
    dependencies = {**package["dependencies"], **package["devDependencies"]}
    expected = {
        "expo": "58.1.3", "react": "19.3.0", "react-native": "npm:react-native-tvos@0.88.0-0",
        "expo-video": "58.0.14", "@react-native-tvos/config-tv": "0.1.7",
        "typescript": "6.0.3", "@types/react": "19.3.3",
    }
    for key, version in expected.items():
        require(dependencies.get(key) == version, f"Review SDK 58 compatibility for {key}")
    require("react-native-tvos" not in dependencies, "Use a single React Native alias")
    require(set(expo["platforms"]) == {"android", "ios"}, "Both native pipelines required")
    require(expo["orientation"] == "landscape", "TV orientation must be landscape")
    require(expo["android"]["package"] and expo["ios"]["bundleIdentifier"], "Missing app ID")
    plugins = {p if isinstance(p, str) else p[0]: {} if isinstance(p, str) else p[1]
               for p in expo["plugins"]}
    tv = plugins.get("@react-native-tvos/config-tv", {})
    require(tv.get("isTV") is True and tv.get("androidTVRequired") is True,
            "TV plugin and Android TV requirement must be explicitly enabled")
    require("expo-video" in plugins, "Video plugin missing")
    print("PASS source config only: Android + iOS pipelines, TV plugin, video, SDK 58 pins")
    return dependencies


def verify_install(dependencies):
    require((APP / "pnpm-lock.yaml").is_file(), "Missing tv-app/pnpm-lock.yaml")
    for key, version in dependencies.items():
        actual = json.loads((APP / "node_modules" / key / "package.json").read_text())
        name = key
        if key == "react-native":
            name, version = version.removeprefix("npm:").rsplit("@", 1)
        require((actual["name"], actual["version"]) == (name, version),
                f"Unexpected installed package for {key}")
    print("PASS installed direct package identities and versions")


def verify_android():
    root = APP / "android"
    props = (root / "gradle/wrapper/gradle-wrapper.properties").read_text()
    require("gradle-9.4.1-bin.zip" in props, "Review generated Gradle wrapper version")
    manifest = ElementTree.parse(root / "app/src/main/AndroidManifest.xml")
    android = "{http://schemas.android.com/apk/res/android}"
    name = android + "name"
    features = {f.get(name): f.get(android + "required") for f in manifest.iter("uses-feature")}
    require(features.get("android.software.leanback") == "true", "Leanback must be required")
    for feature in ("android.hardware.touchscreen", "android.hardware.faketouch"):
        require(features.get(feature) == "false", f"{feature} must be optional")
    require(any(intent.find(f"action[@{name}='android.intent.action.MAIN']") is not None
                and intent.find(f"category[@{name}='android.intent.category.LEANBACK_LAUNCHER']") is not None
                for intent in manifest.findall("application/activity/intent-filter")),
            "Missing Leanback main launcher")
    print("PASS Android TV source manifest and Gradle wrapper. Inspect merged manifest too.")


def verify_tvos():
    root = APP / "ios"
    require(re.search(r"platform\s+:tvos\b", (root / "Podfile").read_text()),
            "Expected tvOS CocoaPods target")
    projects = list(root.glob("*.xcodeproj/project.pbxproj"))
    require(len(projects) == 1, "Expected one generated Xcode app project")
    pbx = projects[0].read_text()
    require("TVOS_DEPLOYMENT_TARGET = 16.4;" in pbx and "SDKROOT = appletvos;" in pbx
            and "TARGETED_DEVICE_FAMILY = 3;" in pbx,
            "Check generated Apple TV device family, SDK and deployment target")
    print("PASS tvOS Podfile and Xcode target markers only. Build and run separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("installed", "android", "tvos"):
        parser.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    try:
        deps = verify_config()
        if args.installed:
            verify_install(deps)
        if args.android:
            verify_android()
        if args.tvos:
            verify_tvos()
    except (OSError, KeyError, ValueError, ElementTree.ParseError) as error:
        raise SystemExit(f"TV verification incomplete: {error}") from error
