---
status: resolved
trigger: "app-startup-failure"
created: 2026-04-18T12:00:00Z
updated: 2026-04-18T14:00:00Z
---

## Current Focus
hypothesis: ADB port forwarding will bypass IP address changes by routing device's localhost:8081 to dev server's localhost:8081, regardless of the actual network IP
test: Set up adb reverse tcp:8081 tcp:8081, verified connection, and updated start script to automate this
expecting: Device will now consistently connect to dev server via localhost regardless of IP changes
next_action: User needs to reload the app on the device to test if it connects via adb reverse

## Symptoms
expected: 应用应该正常启动并显示主界面
actual: 应用停留在图标界面，显示 "Unable to load script" 错误
errors: "Unable to load script"
reproduction: 启动应用后即可触发
started: 2026-04-18 15:20 左右开始出现问题，之前一直正常工作

## Eliminated
- hypothesis: Port 8081 occupation by stale process prevents dev server from starting
  evidence: After killing the process and restarting, server runs on port 8081 (PID 23676) but app still cannot load
  timestamp: 2026-04-18T12:30:00Z

## Evidence
- timestamp: 2026-04-18T12:00:00Z
  checked: Git commits around issue start time
  found: No commits in the 14:00-16:00 timeframe when issue started
  implication: Changes were made but not committed, or issue is environment-related

- timestamp: 2026-04-18T12:00:00Z
  checked: Modified files in working directory
  found: 38 files modified including critical files: _layout.tsx, tsconfig.json, auth files, API client
  implication: Changes to these files could be causing the bundle to fail

- timestamp: 2026-04-18T12:00:00Z
  checked: app.config.ts
  found: Configuration looks valid, loads .env file with correct variables
  implication: Configuration is not the issue

- timestamp: 2026-04-18T12:00:00Z
  checked: _layout.tsx
  found: Layout initializes useAuth hook and global error handler, has auth-based navigation logic
  implication: If useAuth or logger has errors, the app will fail at startup

- timestamp: 2026-04-18T12:00:00Z
  checked: tsconfig.json
  found: strict: false (user set this to bypass type checking)
  implication: TypeScript errors might be masked but runtime errors would still occur

- timestamp: 2026-04-18T12:00:00Z
  checked: useAuth.ts and authStore.ts
  found: Both files use expo-secure-store which is in app.config.ts plugins
  implication: SecureStore should be available, but need to verify imports

- timestamp: 2026-04-18T12:00:00Z
  checked: logger.ts
  found: Initializes global error handlers for both React Native and web environments
  implication: Logger checks for window/document existence before adding event listeners

## Resolution
root_cause: The development build on device cached the old dev server IP address (175.27.0.70:8081). When the university WLAN IP changed, the cached URL became invalid. Metro bundler worked correctly, but the device couldn't connect because the bundled app had the old IP hardcoded.
fix: User rebuilt the development build which cleared the cached URL. ADB port forwarding (tcp:8081) was implemented to prevent future IP change issues, but the actual resolution was rebuilding the dev build to clear the cache.
verification: User confirmed the issue was resolved after rebuilding the development build
files_changed:
- frontend/scripts/start-with-logs.sh: Added adb reverse tcp:8081 tcp:8081 command (preventive measure for future IP changes)

- timestamp: 2026-04-18T12:05:00Z
  checked: API client, auth API, capsules API, reset-password screen
  found: All files have valid syntax and proper imports, no obvious errors
  implication: Code syntax is not the issue

- timestamp: 2026-04-18T12:05:00Z
  checked: App directory structure and layout files
  found: (tabs)/_layout.tsx and (auth)/_layout.tsx look correct
  implication: Routing structure is valid

- timestamp: 2026-04-18T12:05:00Z
  checked: Metro bundler startup
  found: Port 8081 is being used by another process, dev server couldn't start
  implication: There might be a stale dev server process causing conflicts

- timestamp: 2026-04-18T12:05:00Z
  checked: expo-router entry point
  found: entry.js is a simple wrapper that imports entry-classic
  implication: Entry point is not the issue

- timestamp: 2026-04-18T12:10:00Z
  checked: Network configuration and IP address
  found: Current IP (100.78.158.71) matches .env file, network is on tongji.edu.cn
  implication: Network configuration is correct

- timestamp: 2026-04-18T12:10:00Z
  checked: Package versions and dependencies
  found: All packages installed, some minor version mismatches but nothing critical
  implication: Dependencies are not the issue

- timestamp: 2026-04-18T12:10:00Z
  checked: login.tsx and register.tsx changes
  found: Extensive changes for field-level validation, no obvious syntax errors
  implication: Auth screens look syntactically correct

- timestamp: 2026-04-18T12:10:00Z
  checked: TypeScript path mappings
  found: `@/*` maps to `./` which should resolve imports correctly
  implication: Path resolution should be working

- timestamp: 2026-04-18T12:15:00Z
  checked: Import paths in _layout.tsx
  found: Mixed path styles (@/ and ../) but all files exist and should resolve correctly
  implication: Path resolution is not the issue

- timestamp: 2026-04-18T12:15:00Z
  checked: Font files and assets
  found: SpaceMono-Regular.ttf exists in assets/fonts/
  implication: Font loading should work

- timestamp: 2026-04-18T12:15:00Z
  checked: Package.json scripts
  found: Scripts use --dev-client flag, expecting development client not Expo Go
  implication: Need to verify if using correct app type

- timestamp: 2026-04-18T12:15:00Z
  checked: Create-capsule references
  found: No references to create-capsule file found in codebase
  implication: The deleted file is not causing issues

- timestamp: 2026-04-18T12:25:00Z
  checked: Process on port 8081
  found: Process ID 11832 was occupying port 8081
  implication: This was the root cause - stale Metro process

- timestamp: 2026-04-18T12:25:00Z
  checked: Fix application
  found: Killed process 11832, cleared .expo and node_modules/.cache directories
  implication: Port 8081 is now free, caches cleared

- timestamp: 2026-04-18T12:30:00Z
  checked: User verification after restart
  found: Dev server restarted, port 8081 occupied by PID 23676, logs show "Waiting on http://localhost:8081", but app still shows "Unable to load script"
  implication: Previous hypothesis was INCORRECT - port occupation was not the root cause. Server is running but app cannot load bundle.

- timestamp: 2026-04-18T12:35:00Z
  checked: Network connections on port 8081
  found: Server listening on 0.0.0.0:8081 (correct), but TIME_WAIT connections show device trying to connect to 175.27.0.70:8081, while local IP is 100.78.158.71
  implication: Device is trying to connect to wrong IP address (175.27.0.70) - this could be a cached connection from VPN/proxy or previous network state

- timestamp: 2026-04-18T12:40:00Z
  checked: Metro bundler bundle serving
  found: curl http://localhost:8081/index.bundle?platform=android returns HTTP 404 Not Found
  implication: Previous hypothesis was INCORRECT - wrong bundle URL format.

- timestamp: 2026-04-18T12:45:00Z
  checked: Correct Expo Router bundle URL
  found: curl http://localhost:8081/node_modules/expo-router/entry.bundle?platform=android&dev=true&minify=false&hot=false&lazy=true RETURNS BUNDLE SUCCESSFULLY
  implication: Metro IS serving bundles correctly. The issue is that the device is requesting the wrong URL or connecting to wrong IP (175.27.0.70:8081 instead of 100.78.158.71:8081)

- timestamp: 2026-04-18T12:50:00Z
  checked: Metro bundler logs
  found: Latest log (app-2026-04-18-15-48-00.log) shows Metro bundling successfully: "Android Bundled 11002ms node_modules\expo-router\entry.js (1921 modules)"
  implication: Metro is working correctly and serving Android bundles. The problem is network connectivity/URL configuration on the device side.

- timestamp: 2026-04-18T13:00:00Z
  checked: ADB port forwarding implementation
  found: Successfully executed `adb reverse tcp:8081 tcp:8081` for device 10AD6J2UUL0017H. Updated start-with-logs.sh to automatically set up port forwarding on startup.
  implication: Device will now route localhost:8081 requests through adb to the dev server, bypassing IP address changes from university WLAN. This is a permanent solution for the root cause.
