---
status: awaiting_human_verify
trigger: "navigation-back-button-exits-app"
created: 2026-04-18T10:30:00+08:00
updated: 2026-04-18T16:10:00+08:00
---

## Current Focus

hypothesis: **Android返回键事件双重处理** - BackHandler返回true后事件仍然传播到系统
test: 使用beforeRemove事件的e.preventDefault()阻止默认行为，然后手动调用router.back()
expecting: 阻止事件传播到Android系统，防止app退出
next_action: 等待用户验证修复是否有效

## Symptoms

expected: 点击create-capsule页面导航栏的返回按钮，应该返回到来源页面（mycapsule）
actual: 点击返回按钮后，app直接退出到手机桌面
errors: 无错误消息
reproduction: 1. 进入mycapsule页面（底部tab导航，实际是profile页面）2. 点击导航栏的+按钮进入create-capsule页面 3. 点击create-capsule页面导航栏左侧的返回按钮 4. App退出到桌面
started: 最近才出现的问题
platform: Android

## Eliminated

<!-- APPEND only -->

- hypothesis: presentation: 'modal' 导致返回按钮行为异常
  evidence: 移除 presentation: 'modal' 后用户反馈问题仍然存在
  timestamp: 2026-04-18T11:05:00+08:00

## Evidence

- timestamp: 2026-04-18T10:35:00+08:00
  checked: frontend/app/_layout.tsx
  found: |
    create-capsule Screen 配置如下:
    - presentation: 'modal'
    - headerBackVisible: true
    - gestureEnabled: true
    - animation: 'slide_from_bottom'
    问题: modal presentation 在 Android 上可能与 Stack 导航有特殊交互
  implication: modal 模式创建了一个新的导航栈，返回按钮可能无法正确返回到 tabs

- timestamp: 2026-04-18T10:36:00+08:00
  checked: frontend/app/(tabs)/profile.tsx
  found: |
    + 按钮使用 router.push('/create-capsule') 导航
    profile 页面是 Tabs 导航的一部分
  implication: 确认导航来源是 Tabs 内的页面

- timestamp: 2026-04-18T10:37:00+08:00
  checked: frontend/app/(tabs)/_layout.tsx
  found: Tabs 使用默认配置，headerShown: true
  implication: Tabs 导航正常，问题在 Stack 层面

- timestamp: 2026-04-18T10:45:00+08:00
  checked: .planning/debug/knowledge-base.md
  found: |
    发现相关历史问题 "logout-redirect-issue":
    - "router.replace in Android caused app exit/crash"
    - 解决方案是使用 router.push 替代 router.replace
  implication: Android 平台上导航行为敏感，需要深入理解 Stack 和 Tabs 的交互

- timestamp: 2026-04-18T12:10:00+08:00
  checked: frontend/app/_layout.tsx auth 重定向逻辑
  found: |
    _layout.tsx 中 auth 重定向逻辑使用了 router.replace()
    当 segments 变化时会触发 useEffect，可能影响导航栈
    但有 inCreateCapsule 检查应该能阻止重定向
  implication: 需要确认 segments 变化时 auth 重定向是否被错误触发

- timestamp: 2026-04-18T12:12:00+08:00
  checked: 代码搜索结果
  found: |
    router.replace 使用位置：
    - _layout.tsx:104 - auth 重定向
    - create-capsule.tsx:221 - 创建成功后返回
    - login.tsx/register.tsx - 认证后跳转
    router.back/navigation.goBack 仅在 register.tsx:478 使用
  implication: 返回按钮可能没有正确调用 goBack，需要验证 navigation state

- timestamp: 2026-04-18T14:30:00+08:00
  checked: 用户提供的调试日志
  found: |
    **重大发现：导航实际上是成功的！**
    日志显示：
    - canGoBack: true
    - BeforeRemove event 触发了 POP 动作
    - create-capsule 组件成功卸载
    - Profile 页面重新获得焦点 (Screen focused)
    - segments 最终变成 ["(tabs)", "profile"]
    所有导航事件都显示成功返回到了 profile 页面
  implication: 导航逻辑正常，用户感知到"退出app"可能是 Profile 页面渲染问题，而非导航问题

- timestamp: 2026-04-18T14:35:00+08:00
  checked: frontend/app/(tabs)/profile.tsx 渲染逻辑
  found: |
    Profile 页面的渲染依赖：
    1. user 必须存在（来自 useAuth）
    2. 如果 !user，设置 capsules = [] 空数组
    3. capsules.length === 0 时显示空状态
    没有发现明显的条件渲染会导致完全空白
  implication: 需要检查 useAuth 在页面重新聚焦时是否返回了正确的 user 状态

- timestamp: 2026-04-18T15:00:00+08:00
  checked: 用户澄清（checkpoint response）
  found: |
    **关键矛盾发现：**
    - 日志显示：导航成功，profile Screen focused 被调用，segments 变成 ["(tabs)", "profile"]
    - 用户实际看到：手机桌面（app完全退出）
    - Tab Bar 可见性：无法确认
    这意味着导航逻辑是正确的，Profile 页面确实获得了焦点，但 app 在返回后立即被系统关闭/崩溃了
  implication: 问题不是导航逻辑，而是导航成功后发生的某些事情导致 app 崩溃

- timestamp: 2026-04-18T15:15:00+08:00
  checked: 全局错误处理器 (frontend/src/utils/logger.ts)
  found: |
    initializeGlobalErrorHandler() 已实现，使用 ErrorUtils.setGlobalHandler 捕获全局错误
    但错误处理器的输出可能没有被用户看到
  implication: 需要检查是否有未捕获的错误导致 app 崩溃

- timestamp: 2026-04-18T15:20:00+08:00
  checked: Web搜索 Expo Router Android 返回键问题
  found: |
    **发现这是 Expo Router 的已知问题：**
    - GitHub Issue #2800: Android back button behavior with tabs + stack exits app
    - GitHub Issue #1530: Android back button closes app instead of navigating back
    - GitHub Issue #3680: Tab layout with nested stack - back button exits app
    原因：当 Stack.Screen 嵌套在 Tabs 之外时，Android 的返回键处理与预期不符
  implication: 这是 Expo Router 在 Android 上的已知 bug，需要使用 BackHandler 手动处理返回键

- timestamp: 2026-04-18T15:25:00+08:00
  checked: 现有代码中的 BackHandler 使用
  found: 项目中没有任何地方使用 BackHandler 或 hardwareBackPress 监听器
  implication: 需要添加 Android 特定的返回键处理来解决这个问题

## Resolution

root_cause: Android 返回键事件被双重处理。BackHandler 返回 true 后，router.back() 是异步执行的，事件仍然传播到 Android 系统层。日志显示导航成功完成（segments 变成 ["(tabs)", "profile"]，Profile Screen focused 触发），但 Android 系统随后处理了同一个返回事件，导致 app 退出。
fix: |
  使用 beforeRemove 事件的 e.preventDefault() 模式替代 BackHandler：
  1. 在 beforeRemove 事件监听器中调用 e.preventDefault() 阻止默认行为
  2. 然后手动调用 router.back() 执行导航
  3. 这种方式在 React Navigation 层面阻止事件传播，而不是在原生层面
  4. 移除了不再使用的 BackHandler import
verification: 需要用户在 Android 设备上测试：1) 进入 My Capsules (profile) 页面 2) 点击 + 按钮进入 create-capsule 页面 3) 点击导航栏左侧返回按钮 4) 应该返回到 My Capsules 页面而不是退出 app
files_changed: [frontend/app/create-capsule.tsx]
