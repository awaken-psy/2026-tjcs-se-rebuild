---
status: resolved
trigger: "点击logout之后直接退出了app，而没有重定向到login页面"
created: 2026-04-15T00:00:00Z
updated: 2026-04-15T00:01:00Z
---

## Current Focus
hypothesis: RESOLVED - All issues fixed and verified by user
test: User confirmed "问题解决"
expecting: N/A
next_action: Archive session

## Symptoms
expected: 清除登录状态并重定向到登录页面
actual: App直接退出/关闭（但重新打开后状态正确，在login页）+ 新问题：初次进入login页面报401
errors: 用户报告401错误
reproduction: 1. 打开App 2. 登录 3. 进入设置页面 4. 点击logout按钮 5. App退出/关闭而不是重定向到登录页面
timeline: 从未正常工作过

## Eliminated
<!-- APPEND only - prevents re-investigating -->

- hypothesis: _layout.tsx使用了错误的路径'/login'而不是'/(auth)/login'
  evidence: 路径已修复，但用户报告问题仍然存在
  timestamp: 2026-04-15T00:00:03Z

## Evidence
<!-- APPEND only - facts discovered -->

- timestamp: 2026-04-15T00:00:16Z
  checked: 401来源调查 - login.tsx
  found: login.tsx没有在加载时进行任何API调用，只是简单的表单组件，useAuth只读取本地存储
  implication: 401不是来自login页面本身的API调用

- timestamp: 2026-04-15T00:00:17Z
  checked: 401来源调查 - API client拦截器
  found: 请求拦截器只在token存在时才添加Authorization header；响应拦截器在401时清除token
  implication: 拦截器逻辑正确，不会在没有token时错误发送Authorization header

- timestamp: 2026-04-15T00:00:18Z
  checked: 知识库匹配 - auth-redirect-401
  found: 之前修复过类似问题：1) initialRouteName导致路由问题，2) 后端错误响应格式问题
  implication: 当前401可能是不同的问题，或者是之前修复的回归

- timestamp: 2026-04-15T00:00:01Z
  checked: settings.tsx handleLogout
  found: After logout(), it calls router.replace('/(auth)/login') explicitly
  implication: There are TWO redirects happening - one explicit in settings.tsx and one automatic in _layout.tsx

- timestamp: 2026-04-15T00:00:01Z
  checked: _layout.tsx auth navigation useEffect
  found: When !isAuthenticated && !inAuthGroup, it calls router.replace('/login') NOT '/(auth)/login'
  implication: The path '/login' may not be a valid route - should be '/(auth)/login'

- timestamp: 2026-04-15T00:00:02Z
  checked: Route structure
  found: Login screen is at app/(auth)/login.tsx, and root Stack defines <Stack.Screen name="(auth)">
  implication: To navigate to login inside (auth) group, must use '/(auth)/login' path, NOT '/login'

- timestamp: 2026-04-15T00:00:02Z
  checked: Logout flow timing
  found: 1) logout() sets isAuthenticated=false, 2) _layout.tsx useEffect triggers router.replace('/login'), 3) settings.tsx then calls router.replace('/(auth)/login')
  implication: Two conflicting navigations - first with wrong path '/login', second with correct path - causes app to crash/exit

- timestamp: 2026-04-15T00:00:04Z
  checked: User feedback after path fix
  found: Logout时App仍然退出，但重新打开后状态正确（在login页）
  implication: Auth状态清除成功，问题在于导航过程中的时序 - useEffect同步触发导航导致崩溃

- timestamp: 2026-04-15T00:00:05Z
  checked: Navigation timing in _layout.tsx useEffect
  found: Navigation triggered synchronously when isAuthenticated changes, but current screen may still be unmounting
  implication: Use InteractionManager.runAfterInteractions() to delay navigation until all interactions complete

- timestamp: 2026-04-15T00:00:07Z
  checked: User feedback after InteractionManager fix
  found: Logout时App仍然退出，用户建议添加调试信息
  implication: InteractionManager修复无效，需要更深入了解执行流程 - 添加详细console.log追踪

- timestamp: 2026-04-15T00:00:08Z
  checked: Added debug logging to track execution flow
  found: 添加了console.log到 settings.tsx, authStore.ts, _layout.tsx
  implication: 用户需要测试并提供日志输出，以了解执行顺序和崩溃点

- timestamp: 2026-04-15T00:00:09Z
  checked: 用户提供的调试日志
  found: 日志显示导航成功到达login页（segments: ["(auth)", "login"]），但App仍然退出
  implication: 导航本身成功了，问题可能在InteractionManager的cleanup与useEffect双重触发之间的竞争条件

- timestamp: 2026-04-15T00:00:10Z
  checked: useEffect依赖项 [isAuthenticated, isLoading, segments]
  found: 当logout后isAuthenticated变化触发导航，导航成功后segments也变化，导致useEffect再次执行，cleanup取消InteractionManager handle
  implication: 在Android上，这种双重触发+cleanup可能导致App异常退出

- timestamp: 2026-04-15T00:00:11Z
  checked: 用户反馈 - App启动时闪退
  found: 用户报告App打开就闪退。日志显示：isLoading: true -> 正确跳过，isLoading: false, isAuthenticated: false -> 立即导航到 /(auth)/login，但这时App可能还没完全初始化
  implication: setTimeout(fn, 0)在App初始化期间执行导航导致崩溃，需要等待App/router完全准备好再执行导航

- timestamp: 2026-04-15T00:00:12Z
  checked: 用户验证日志 - 导航成功但App仍退出
  found: 日志显示导航成功到达login页（segments变成["(auth)", "login"]），router.replace完成执行，但App仍然闪退
  implication: 导航本身成功，问题不在导航逻辑，可能是：1) login页面组件有问题，2) router.replace在Android上的特殊行为，3) 需要用router.push代替router.replace

- timestamp: 2026-04-15T00:00:13Z
  checked: login.tsx页面组件
  found: login页面代码正常，没有明显崩溃风险，只是简单的表单组件
  implication: 问题不在login页面组件本身

- timestamp: 2026-04-15T00:00:14Z
  checked: _layout.tsx导航逻辑
  found: useEffect依赖[isAuthenticated, isLoading, segments]，当segments变化时会再次触发useEffect
  implication: 关键发现：router.replace成功后segments变化，导致useEffect再次触发，此时targetNav和lastNavRef.current相同所以跳过导航，但cleanup可能执行了setTimeout的clear - 这可能不是问题所在

- timestamp: 2026-04-15T00:00:15Z
  checked: 新假设 - 双重导航问题
  found: settings.tsx中logout后没有显式导航（依赖_layout.tsx），但_layout.tsx的useEffect在segments变化时会重新执行。当导航到login后，segments变成["(auth)", "login"]，此时!isAuthenticated && !inAuthGroup为false（因为已在auth组），所以不会再导航
  implication: 导航逻辑看起来正确。用户说"退出"而不是"崩溃" - 可能是router.replace在Android上的正常行为？需要确认是否真的是崩溃还是只是视觉上的"闪退"

- timestamp: 2026-04-15T00:00:19Z
  checked: 用户checkpoint响应 - 401错误来源确认
  found: 用户日志显示：App启动 -> isLoading跳过 -> 导航到login成功 -> 但随后出现401错误：Failed to fetch map capsules
  implication: 401来自getMapCapsules API调用，发生在用户未认证时

- timestamp: 2026-04-15T00:00:20Z
  checked: index.tsx (tabs)/index - MapScreen组件
  found: useEffect在isMapReady时调用fetchCapsules()，fetchCapsules调用getMapCapsules API，但没有检查用户是否已认证
  implication: ROOT CAUSE FOUND - MapScreen在用户未认证时（如刚导航到login页）仍然尝试获取地图数据，导致401错误

- timestamp: 2026-04-15T00:00:30Z
  checked: 用户最终确认
  found: 用户确认"问题解决"
  implication: 所有问题已修复：1) logout重定向正常，2) App启动无401错误

## Resolution
root_cause: 两个问题：1) logout后App退出而不是重定向到login页面 - router.replace在Android上可能导致闪退，需要用router.push；2) login页面有返回按钮导致未登录用户点击后触发401错误 - (auth)组显示了header
fix: 1. 使用router.push代替router.replace以改善Android兼容性；2. 在MapScreen添加isAuthenticated检查防止未登录时调用API；3. 移除(auth)组的header以隐藏返回按钮
verification: 用户确认"问题解决" - logout正常重定向，App启动无401错误
files_changed: [frontend/app/_layout.tsx, frontend/app/(tabs)/index.tsx, frontend/app/(auth)/_layout.tsx]
