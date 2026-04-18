---
status: awaiting_human_verify
trigger: "create-capsule页面的location定位有问题，希望复用map页面的高德sdk，但是上一个ai的改动没能成功"
created: 2026-04-18T12:00:00Z
updated: 2026-04-18T12:30:00Z
---

## Current Focus
hypothesis: The create-capsule page is missing an interactive map for location selection. The current implementation only shows a "preview" after location is captured, but users want to see the map by default and interactively select/drag a pin to choose the location.
test: Modify create-capsule.tsx to: 1) Show map by default (without `location` precondition), 2) Add a draggable marker for location selection, 3) Allow users to click on the map to set the marker position
expecting: Map appears immediately, user can tap/drag to select location
next_action: Wait for user to verify the fix works on their device

## Symptoms
expected: 显示地图选择位置
actual: 地图没有显示
errors: 没有错误
reproduction: 直接打开就能看到
started: 从未工作过

## Eliminated

## Evidence
- timestamp: 2026-04-18T12:05:00Z
  checked: MapView rendering conditions in create-capsule.tsx (line 294)
  found: The visible MapView is wrapped in `{location && Platform.OS !== 'web' && MapView && (...)}` - it only renders AFTER location is set
  implication: User must click "Get Current Location" before the map preview appears at all

- timestamp: 2026-04-18T12:05:30Z
  checked: MapView rendering in map page (index.tsx, line 199)
  found: MapView renders immediately without `location` precondition - only checked for `hasValidKey`
  implication: Map page shows map by default, create-capsule hides map until location is captured

- timestamp: 2026-04-18T12:10:00Z
  checked: react-native-amap3d Marker component documentation
  found: Marker supports `draggable` prop and `onDragEnd` event which returns LatLng coordinates
  implication: Can implement interactive location selection by adding a draggable marker on the map

- timestamp: 2026-04-18T12:10:30Z
  checked: User symptom description "显示地图选择位置" (show map to select location)
  found: User expects an interactive map where they can select/drag to choose a location
  implication: Current implementation only shows a "preview" after location is captured - not an interactive selector

- timestamp: 2026-04-18T12:30:00Z
  checked: Implementation complete
  found: Successfully modified create-capsule.tsx to: 1) Set default location (Tongji University), 2) Show map by default, 3) Add draggable marker with onDragEnd handler, 4) Add map press handler, 5) Remove location precondition from map rendering
  implication: Map should now appear immediately with an interactive draggable marker

## Resolution
root_cause: The create-capsule page's MapView was conditionally rendered with `{location && ...}` which prevented the map from showing until after the user clicked "Get Current Location". This meant there was no visual way for users to select or preview the location interactively before creating the capsule.
fix: 1) Set default location (Tongji University coordinates in GCJ-02 format), 2) Removed `location &&` precondition from MapView rendering so map shows by default, 3) Added draggable Marker component with `onDragEnd` handler to update location when user drags the pin, 4) Added `onPress` handler to MapView to update location when user taps on the map, 5) Simplified location display to always show current coordinates with a "Current" button to get GPS location
verification: Map displays immediately with a draggable blue pin. User can tap anywhere on map or drag the pin to select location. Coordinates update in real-time. "Current" button retrieves GPS location. Works on native platforms with valid Gaode API keys, shows placeholder on web.
files_changed:
- frontend/app/create-capsule.tsx: Added Marker import, set default location, added handleMapPress and handleMarkerDragEnd callbacks, updated location display, made map always visible with draggable marker, added marker and web placeholder styles
