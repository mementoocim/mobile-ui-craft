# Platform guide

[Detect by hand](#detect-by-hand) · [Adaptive layout](#adaptive-layout-by-framework) · [Android](#android) · [iOS](#ios) · [Shared UI](#shared-ui) · [Type and assets](#type-and-assets)

A decision catalog, not an installation list. Reuse the app's [design system](design-system.md) and native controls first. Introduce a dependency only for a specific gap within scope. Check current first-party docs, lockfile version, platform support, maintenance, license, accessibility, app size and fallback behavior. Avoid framework migration, SDK upgrades or unrelated installs as side effects of styling.

## Detect by hand

The read-only detector lists evidence, not authoritative build targets. It samples paths and imports, skips hidden, dependency and build folders, and never runs project code. Trace the route yourself when its output is incomplete or conflicting.

| Signals to reconcile | Decision |
| --- | --- |
| Android application plugin, manifest, active flavor, minSdk, Gradle catalog | Determine the owning module and whether the screen uses Compose, XML/Views or both. Follow the existing host. |
| Xcode target, supported platforms, deployment version, Swift package targets, SwiftUI View or UIKit controller | Check iPhone/iPad support. Swift alone could be for macOS. Trace hosting controllers and representables. |
| React Native or Expo dependency, app config, router entry, .ios/.android extensions | Check Expo SDK, architecture and resolved packages. Native host folders may be generated. |
| Flutter SDK in pubspec, widget imports and app runners | Check which platforms ship. Select Material or Cupertino behavior per interaction. |
| Kotlin Multiplatform plugins, commonMain, androidMain, iosMain | Determine whether UI or only data is shared. Compose alone does not prove Android-only. |
| Capacitor, Ionic or Cordova packages with android/ios folders | The screen is web code in a WebView. Edit the web source. Respect safe area insets, the hardware back button and the installed UI kit's platform modes. |
| NativeScript packages, or a .NET project with `UseMaui` | Use the framework's own layouts and controls. Check platform-specific files, handlers and styles. |
| Multiple apps or hybrid hosts | Scope to the relevant application. Respect the framework of any embedded WebView or native island. |
| No project yet | Use the requested platform and stack. If unspecified and code depends on the answer, ask once. For concepts, show platform-neutral layouts and disclose the assumption. |

For anything else, find the file that renders the visible text, then follow its imports to the UI toolkit.

## Adaptive layout by framework

Respond to the space and text size the screen actually has, not the device name. Verify each API against the installed version.

| Framework | Available width | Larger text |
| --- | --- | --- |
| Jetpack Compose | `currentWindowAdaptiveInfo()`, `NavigationSuiteScaffold`, list-detail scaffolds, `BoxWithConstraints` for one component | `sp` for text, `heightIn(min = …)` in place of `height(…)`, `FlowRow` |
| Android Views | Resource qualifiers such as `sw600dp`, `ConstraintLayout`, `SlidingPaneLayout` | `sp`, `wrap_content` with `minHeight` |
| SwiftUI | `horizontalSizeClass`, `NavigationSplitView`, `ViewThatFits` | Text styles, `@ScaledMetric`, `dynamicTypeSize.isAccessibilitySize` to switch from `HStack` to `VStack` |
| UIKit | Trait collections, `UISplitViewController`, stack views | `UIFontMetrics`, `adjustsFontForContentSizeCategory`, self-sizing cells |
| React Native, Expo | `useWindowDimensions()`, flex wrapping | Leave `allowFontScaling` on, read `fontScale`, use `minHeight` |
| Flutter | `LayoutBuilder`, `MediaQuery.sizeOf`, `NavigationRail` | `MediaQuery.textScalerOf`, `Wrap`, no fixed-height rows |
| Ionic, Capacitor | Container and media queries, `ion-split-pane` | `rem` sizes, `min-height` |
| .NET MAUI | `AdaptiveTrigger`, `OnIdiom`, `FlexLayout` | `FontAutoScalingEnabled`, `MinimumHeightRequest` |

Cap text scaling only in compact bars, and only when the full label is available another way.

## Android

- [Material 3](https://developer.android.com/develop/ui/compose/designsystems/material3) and [adaptive layouts](https://developer.android.com/develop/ui/compose/layouts/adaptive) for Compose projects. Use existing themes for Views. Respect [mixed hosts](https://developer.android.com/develop/ui/compose/migrate/interoperability-apis). Do not adopt experimental components without checking the installed version.
- Draw [edge to edge](https://developer.android.com/develop/ui/compose/system/insets-ui) and pad with insets. Apps that target Android 15 or later get it by default. Preserve predictive back, keyboard behavior and resizing.
- [Material Symbols](https://developers.google.com/fonts/docs/material_symbols) for familiar actions. Match size, optical weight and selected state.
- [Compose Animation](https://developer.android.com/develop/ui/compose/animation/choose-api) for state transitions. Keep physical feedback consistent with user settings.

## iOS

- [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/), [SwiftUI](https://developer.apple.com/xcode/swiftui/) or the existing [UIKit host](https://developer.apple.com/documentation/swiftui/uihostingcontroller). Preserve safe areas, system gestures, focus and Dynamic Type.
- Prefer standard navigation bars, tab bars, toolbars and sheets. They pick up the current system appearance by themselves. Custom bar backgrounds can fight it.
- [SF Symbols](https://developer.apple.com/design/human-interface-guidelines/sf-symbols) for familiar controls. Retain [tab labels](https://developer.apple.com/design/human-interface-guidelines/tab-bars) by default. Avoid transferring Apple-only assets to other platforms.
- [tabViewBottomAccessory](https://developer.apple.com/documentation/swiftui/view/tabviewbottomaccessory%28content%3A%29) for a persistent control where supported, with a bottom inset or toolbar fallback on older versions. Use [SwiftUI motion](https://developer.apple.com/documentation/swiftui/animations) with reduced-motion alternatives.

## Shared UI

- [React Native platform overrides](https://reactnative.dev/docs/platform-specific-code), [Flutter adaptations](https://docs.flutter.dev/ui/adaptive-responsive/platform-adaptations) and [Compose Multiplatform](https://kotlinlang.org/docs/multiplatform/compose-multiplatform-and-jetpack-compose.html) each require checking both host experiences. Share colors, hierarchy and assets. Adapt back navigation, dialogs, controls, pickers, keyboard, text scaling and gestures.
- [Expo UI](https://docs.expo.dev/versions/latest/sdk/ui/) offers native controls when compatible. Preserve existing NativeWind, Tamagui or component library conventions. Consider Gesture Handler with [Reanimated](https://docs.swmansion.com/react-native-reanimated/docs/guides/compatibility/) for gesture-driven motion. Reanimated 4 requires the New Architecture. Reserve Skia for custom rendering.
- Prefer a native fade, progress indicator or spring for small changes. [Rive](https://rive.app/docs/editor/state-machine/state-machine) suits interactive illustration states. Lottie suits exported timelines on [iOS](https://github.com/airbnb/lottie-ios) and [Android](https://github.com/airbnb/lottie-android). Avoid adding either just for shimmer. Keep a static alternative and check asset rights.

## Type and assets

- Reuse brand or system text styles first. System fonts already cover most scripts and scale correctly. For anything else check license, glyphs, weights and file size on the exact font file before bundling. [Choosing a typeface](fonts.md) covers the checks and each framework's settings.
- Check the characters this product needs: its currency sign, accented letters, non-Latin scripts, real minus sign and decimal punctuation. A missing glyph falls back to another font mid-word.
- For amounts and measurements, enable tabular digits, align by precision and preserve locale formatting. Test a narrow and a wide value such as 1,111.11 and 8,888.88, a seven-digit amount, a negative and zero, in the product's currency.
- Use custom vector wordmarks and illustrations for identity. Give interactive icons localized names and adequate hit areas.
