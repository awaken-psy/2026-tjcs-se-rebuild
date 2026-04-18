---
created: 2026-04-18T15:09:36.945Z
title: 移除地图热力图功能
area: ui
files:
  - frontend/app/(tabs)/index.tsx:242-247
  - frontend/app/(tabs)/index.tsx:223-238
  - frontend/app/(tabs)/index.tsx:10
  - frontend/app/(tabs)/index.tsx:128-132
  - frontend/src/stores/mapStore.ts
  - frontend/src/api/map.ts
---

## Problem

地图页面 (index.tsx) 中存在热力图相关功能，但用户想要移除这些功能。需要删除：

1. 热力图切换按钮 (FAB 组件，第 242-247 行)
2. 热力图圆点渲染逻辑 (第 223-238 行)
3. 热力图数据获取逻辑 (useEffect，第 128-132 行)
4. 相关的 API 调用 `getHeatmap`
5. mapStore 中的热力图相关状态和方法

## Solution

1. 移除 `frontend/app/(tabs)/index.tsx` 中的：
   - `getHeatmap` 导入
   - 热力图 useEffect (第 128-132 行)
   - 热力图 Circle 组件渲染 (第 223-238 行)
   - 热力图 FAB 按钮 (第 242-247 行)
   - `heatmapVisible`, `heatmapPoints` 等 store 相关解构

2. 检查并移除 `frontend/src/stores/mapStore.ts` 中的热力图相关状态和方法

3. 检查并移除 `frontend/src/api/map.ts` 中的 `getHeatmap` API 函数

4. 清理未使用的导入
