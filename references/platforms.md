# Platform and library selection

Use this as a decision catalog, not an installation list. First reuse the app's design system and native controls. Introduce a dependency only for a specific gap within scope. Check current first-party docs, lockfile version, platform support, maintenance, license, accessibility, app size, offline requirements and fallback behavior. Explain material tradeoffs. Avoid framework migration, SDK upgrades or unrelated installs as side effects of styling.

## Manual detection and routing

The read-only detector lists evidence, not authoritative build targets. It samples paths and imports, skips hidden folders and common dependency/build trees and caps large scans. It never runs package scripts. Manually trace the route when output is incomplete or conflicting. A manifest can describe a library, test host or stale target. Verify which screen is actually compiled.

| Signals to reconcile | Decision |
| --- | --- |
| Android application plugin, manifest, active flavor, minSdk, Gradle catalog | Determine the owning module and whether the screen uses Compose, XML/Views or both. Follow the existing host. |
| Xcode target, supported platforms, deployment version, Swift package targets, SwiftUI View or UIKit controller | Check iPhone/iPad support. Swift alone could be for macOS. Trace hosting controllers and representables. |
| React Native or Expo dependency, app config, router entry, .ios/.android extensions | Check Expo SDK, RN architecture and resolved packages. Native host folders may be generated. Inspect platform-specific modules before changing shared code. |
| Flutter SDK in pubspec, widget imports and app runners | Check which platforms ship. Select Material or Cupertino behavior per interaction. |
| Kotlin Multiplatform plugins, commonMain, androidMain, iosMain | Determine whether UI or only data is shared. Compose alone does not prove Android-only. |
| Multiple apps or hybrid hosts | Scope the scan to the relevant application. Identify any embedded WebView or native island. Respect its framework and host constraints. |
| No project yet | Use the requested platform and stack. If unspecified and code depends on the answer, ask once. For concepts without a target, show platform-neutral layouts and disclose the assumption. |

## Android

- [Material 3](https://developer.android.com/develop/ui/compose/designsystems/material3) and [adaptive layouts](https://developer.android.com/develop/ui/compose/layouts/adaptive) for Compose projects. Use existing themes for Views. Respect [mixed hosts](https://developer.android.com/develop/ui/compose/migrate/interoperability-apis). Do not adopt experimental components without checking the installed version.
- Use [Material Symbols](https://developers.google.com/fonts/docs/material_symbols) for familiar actions. Match size, optical weight and selected state. Preserve system back, insets, IME behavior and resizing.
- Try [Compose Animation](https://developer.android.com/develop/ui/compose/animation/choose-api) for state transitions. Keep physical feedback consistent with user settings.

## iOS

- Use [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/), [SwiftUI](https://developer.apple.com/xcode/swiftui/) or the existing [UIKit host](https://developer.apple.com/documentation/swiftui/uihostingcontroller). Preserve safe areas, system gestures, focus and Dynamic Type.
- [SF Symbols](https://developer.apple.com/design/human-interface-guidelines/sf-symbols) for familiar Apple controls. Retain [tab labels](https://developer.apple.com/design/human-interface-guidelines/tab-bars) by default. Use original SVG assets for branded controls through the existing asset pipeline. Avoid transferring Apple-only assets to other platforms.
- [tabViewBottomAccessory](https://developer.apple.com/documentation/swiftui/view/tabviewbottomaccessory%28content%3A%29) for persistent capture where supported. Provide an appropriate existing bottom inset or toolbar fallback on older versions. Use [SwiftUI motion](https://developer.apple.com/documentation/swiftui/animations) with reduced-motion alternatives.

## Shared UI

- [Expo UI](https://docs.expo.dev/versions/latest/sdk/ui/) offers native controls when compatible. Check both platforms. Preserve existing NativeWind, Tamagui or React Native Reusables conventions if present. Consider Gesture Handler with [Reanimated](https://docs.swmansion.com/react-native-reanimated/docs/guides/compatibility/) for gesture-driven motion. Reanimated 4 requires New Architecture. Use Gorhom Bottom Sheet only when its gesture and keyboard behavior solves an actual gap. Reserve Skia for custom rendering. Prefer Expo Haptics or Blur only when platform support, accessibility and performance justify them.
- [React Native platform overrides](https://reactnative.dev/docs/platform-specific-code), [Flutter adaptations](https://docs.flutter.dev/ui/adaptive-responsive/platform-adaptations) and [Compose Multiplatform](https://kotlinlang.org/docs/multiplatform/compose-multiplatform-and-jetpack-compose.html) each require checking both host experiences. Share colors, hierarchy and assets. Adapt back navigation, dialogs, controls, pickers, keyboard, typography scaling and gestures.
- Prefer a native fade, progress indicator or spring for small changes. [Rive](https://rive.app/docs/editor/state-machine/state-machine) suits interactive illustration states. Lottie suits exported timeline assets on [iOS](https://github.com/airbnb/lottie-ios) and [Android](https://github.com/airbnb/lottie-android). Avoid adding either runtime just for shimmer. Keep a static alternative and check asset rights.

## Type and assets

- Reuse brand or system text styles first. [Allo](https://allo.joshpuckett.me/) offers adjustable roundness and tabular figures. [Inter](https://rsms.me/inter/) works for dense forms. Geist, Manrope and Plus Jakarta Sans are further candidates. Check license, glyphs and weights on the exact font file before bundling.
- For money, enable tabular digits on the numeric role, align by precision and preserve locale formatting. Test ₱1,111.11 vs ₱8,888.88, ₱1,234,567.89, negative values and zero at regular and semibold. Verify ₱, Ñ, ñ, real minus sign and decimal punctuation, plus fallback. One tested DM Sans 4.004 build lacked ₱ and equal-width digits. Recheck any other build.
- Keep one icon family per context. Consider Lucide or Phosphor if already suitable and licensed. Use custom vector wordmarks and illustrations for identity. Give interactive icons localized names and adequate hit areas.
