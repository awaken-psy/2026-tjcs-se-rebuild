---
created: 2026-04-18T03:25:52.579Z
title: 添加 mycapsule 页面顶部按钮
area: ui
files:
  - frontend/app/(tabs)/profile.tsx
  - frontend/app/(tabs)/_layout.tsx:43
---

## Problem

My Capsules 页面（profile.tsx）需要在顶部标题行添加操作按钮。当前页面顶部只有筛选器切换按钮，缺少创建、删除和统计胶囊的操作入口。

## Solution

在 My Capsules 页面顶部（和标题 "My Capsules" 同一行）最右侧添加三个按钮：

1. **创建胶囊按钮** - 使用加号图标（MaterialIcons: add）
2. **删除胶囊按钮** - 使用垃圾桶图标（MaterialIcons: delete）
3. **统计按钮** - 使用统计图标（MaterialIcons: analytics）

**当前任务范围：** 仅添加按钮的 UI 布局，不实现具体功能（如点击事件处理、API 调用等）。

按钮应该放在导航栏右侧，需要使用 expo-router 的 headerRight 选项来配置。
