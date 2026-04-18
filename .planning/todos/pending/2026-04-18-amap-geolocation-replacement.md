---
created: 2026-04-18T13:22:03.103Z
title: 高德定位SDK替换expo-location可行性研究
area: ui
files:
  - frontend/app/create-capsule.tsx:1-82
  - frontend/src/utils/coords.ts
  - frontend/node_modules/react-native-amap-geolocation/README.md
---

## Problem

当前 `create-capsule.tsx` 使用 `expo-location` (原生GPS) 进行定位，然后通过 `wgs84ToGcj02` 手动转换为 GCJ-02 坐标。用户希望改用高德SDK进行定位，因为：

1. 高德定位在中国境内更准确
2. 直接返回 GCJ-02 坐标，无需手动转换
3. 用户已确认高德带地图渲染的SDK (`react-native-amap3d`) 会有路由导航问题

用户需要一个**纯定位SDK**（不包含地图渲染），研究替换的可行性。

## Solution

### 已发现的纯定位SDK

项目中**已安装**但未使用：`react-native-amap-geolocation` v1.2.3

**特点**：
- 官方说明："注意：该项目目前只维护，不加新功能"
- 支持 Android + iOS
- 提供 Web 标准 Geolocation API 接口
- **纯定位模块，不含地图渲染** ✓ 符合需求
- 直接返回 GCJ-02 坐标（无需转换）

### 可行性分析

**优势**：
1. SDK 已在 `package.json` 中安装，无需额外依赖
2. 接口与 Web Geolocation API 兼容，迁移成本低
3. 无需手动坐标转换，减少计算开销
4. 在中国境内定位精度更高

**风险/注意事项**：
1. 项目处于"只维护"状态，不添加新功能
2. 需要配置高德 API Key（Android/iOS 各一个）
3. 需要处理权限请求（与 expo-location 类似）
4. 需要确认与 Expo 的兼容性

### 替换方案

```javascript
// 当前代码 (expo-location)
import * as Location from 'expo-location';
const position = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
const gcjCoords = wgs84ToGcj02(latitude, longitude);

// 替换后 (react-native-amap-geolocation)
import { init, Geolocation } from 'react-native-amap-geolocation';
await init({ ios: 'API_KEY', android: 'API_KEY' });
Geolocation.getCurrentPosition(({ coords }) => {
  // coords 直接是 GCJ-02 坐标
});
```

### 待确认

- [ ] Expo 兼容性（是否需要 config plugin）
- [ ] 高德 API Key 申请位置
- [ ] iOS 权限配置
- [ ] Android 权限配置
- [ ] 是否支持后台定位（如果需要）
