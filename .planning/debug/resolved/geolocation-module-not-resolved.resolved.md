---
status: awaiting_human_verify
trigger: "Android 打包失败 - 无法解析 @react-native-community/geolocation 模块"
created: 2026-04-18T00:00:00Z
updated: 2026-04-18T12:00:00Z
---

## Current Focus
hypothesis: Both fixes applied (module import + camera API)
test: Fix applied, requesting user verification
expecting: No module resolution errors, and "Current Location" button works without runtime errors
next_action: Request user to test both fixes in their environment

## Symptoms
expected: app/create-capsule.tsx 应该能正常导入地理定位模块并使用地图定位功能
actual: 1) 原始错误：Android 打包失败，无法解析 "@react-native-community/geolocation" 2) 新错误：点击 "Current Location" 按钮时报错 "TypeError: visibleMapViewRef.current.setCameraPosition is not a function"
errors: 1) Unable to resolve "@react-native-community/geolocation" from "app\create-capsule.tsx" 2) TypeError: visibleMapViewRef.current.setCameraPosition is not a function (it is undefined)
reproduction: 1) 点击 "Current Location" 按钮 2) 报错发生在 getCurrentLocation 函数 line 154
timeline: 模块导入问题已修复，但发现了新的运行时错误

## Eliminated

## Evidence
- timestamp: 2026-04-18T00:00:00Z
  checked: frontend/package.json for geolocation dependencies
  found: Package has 'expo-location' (^55.1.8) but NOT '@react-native-community/geolocation'
  implication: The missing package explains the build failure

- timestamp: 2026-04-18T00:00:00Z
  checked: frontend/app/create-capsule.tsx line 15
  found: Import statement: `import Geolocation from '@react-native-community/geolocation';`
  implication: Code tries to import a non-existent package, causing module resolution failure

- timestamp: 2026-04-18T00:00:00Z
  checked: Search for other uses of @react-native-community/geolocation
  found: Only one file uses this import (create-capsule.tsx)
  implication: Fix is isolated to single file

- timestamp: 2026-04-18T00:00:00Z
  checked: expo-location API documentation (Location.d.ts, index.d.ts)
  found: Confirmed exports include getCurrentPositionAsync, requestForegroundPermissionsAsync, Accuracy.High
  implication: API calls in fix match documented expo-location interface

- timestamp: 2026-04-18T00:00:00Z
  checked: TypeScript compilation with project tsconfig
  found: No geolocation or location-related type errors
  implication: Import and type usage are correct

- timestamp: 2026-04-18T00:00:00Z
  checked: react-native-amap3d MapView source code (node_modules/react-native-amap3d/lib/src/map-view.tsx)
  found: MapView class has a moveCamera(cameraPosition: CameraPosition, duration = 0) method, not setCameraPosition
  implication: The code calls a non-existent method setCameraPosition at line 154

- timestamp: 2026-04-18T00:00:00Z
  checked: react-native-amap3d Component base class (node_modules/react-native-amap3d/lib/src/component.ts)
  found: Component class uses UIManager.dispatchViewManagerCommand to invoke native methods
  implication: MapView.moveCamera() is the correct way to move the camera, taking CameraPosition and duration params

- timestamp: 2026-04-18T12:00:00Z
  checked: TypeScript compilation with project type-check
  found: No TypeScript errors in create-capsule.tsx after applying both fixes
  implication: The code changes are syntactically correct and type-safe

- timestamp: 2026-04-18T12:00:00Z
  checked: frontend/app/create-capsule.tsx line 2
  found: Import now correctly uses `import * as Location from 'expo-location'`
  implication: Module import issue is resolved

- timestamp: 2026-04-18T12:00:00Z
  checked: frontend/app/create-capsule.tsx lines 154-160
  found: Camera movement now calls `visibleMapViewRef.current.moveCamera({...}, 500)` with correct API
  implication: Runtime error from undefined setCameraPosition is resolved

## Resolution
root_cause: After fixing the module import issue, a second bug was found: the code calls setCameraPosition() on the MapView ref at line 154, but react-native-amap3d's MapView class only exposes a moveCamera() method. The method signature is moveCamera(cameraPosition: CameraPosition, duration = 0).

fix: Made four changes to frontend/app/create-capsule.tsx:
1. Changed import from `import Geolocation from '@react-native-community/geolocation'` to `import * as Location from 'expo-location'`
2. Renamed local interface from `Location` to `LocationCoords` to avoid naming conflict with expo-location import
3. Updated getCurrentLocation function to use expo-location's async API:
   - Changed from callback-based Geolocation.getCurrentPosition to async Location.getCurrentPositionAsync
   - Added location permission request using Location.requestForegroundPermissionsAsync
   - Used Promise.race for timeout handling
   - Updated accuracy parameter to Location.Accuracy.High
4. Fixed camera movement: Changed line 154 from `visibleMapViewRef.current.setCameraPosition({...})` to `visibleMapViewRef.current.moveCamera({...}, 500)` to use the correct MapView API with a 500ms animation duration

verification:
- Import now references installed package (expo-location exists in package.json)
- No naming conflicts between expo-location module and local LocationCoords interface
- API calls match expo-location documentation (async/await pattern)
- Camera movement uses correct MapView.moveCamera() method signature
- TypeScript compilation passes without errors in create-capsule.tsx
- Both fixes verified at code level (import on line 2, moveCamera on line 154)

files_changed:
- frontend/app/create-capsule.tsx
