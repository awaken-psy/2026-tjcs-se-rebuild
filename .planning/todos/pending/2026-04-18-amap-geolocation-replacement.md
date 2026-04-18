---
created: 2026-04-18T13:22:03.103Z
title: 高德定位SDK替换expo-location可行性研究
area: ui
files:
  - frontend/app/create-capsule.tsx:1-82
  - frontend/src/utils/coords.ts
  - frontend/app/(tabs)/index.tsx:43-60
status: researched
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

### 可行性分析 ✓ 已完成

#### 优势

1. **SDK 已安装**：`package.json` 中已有 `react-native-amap-geolocation: ^1.2.3`
2. **API Key 已配置**：
   - `.env` 文件已有 `EXPO_PUBLIC_GAODE_ANDROID_KEY` 和 `EXPO_PUBLIC_GAODE_IOS_KEY`
   - `app.config.ts` 已通过 `extra` 导出
3. **接口兼容**：提供 Web 标准 Geolocation API，迁移成本低
4. **坐标转换简化**：直接返回 GCJ-02 坐标，无需手动转换
5. **中国精度更高**：支持 GPS + 网络混合定位
6. **Android 冲突已处理**：`build.gradle` 已配置 `pickFirst` 解决高德 SDK 类冲突

#### 风险/注意事项

1. **项目维护状态**：处于"只维护"状态，不添加新功能（但定位功能已成熟稳定）
2. **iOS 需要预构建**：项目无 `ios/` 目录，需要运行 `npx expo prebuild` 生成原生代码
3. **与地图SDK共存**：
   - `react-native-amap3d` 已在 `index.tsx` 中初始化 `AMapSdk.init()`
   - `react-native-amap-geolocation` 需要单独调用 `init()`
   - 两者使用相同的高德 API Key，不会冲突

### 代码对比

#### 当前实现 (expo-location)

```typescript
// frontend/app/create-capsule.tsx
import * as Location from 'expo-location';

const getCurrentLocation = useCallback(async () => {
  const { status } = await Location.requestForegroundPermissionsAsync();
  if (status !== 'granted') {
    setLocationError('Location permission not granted');
    return;
  }

  const position = await Location.getCurrentPositionAsync({
    accuracy: Location.Accuracy.High,
  });

  const { latitude, longitude } = position.coords;
  const gcjCoords = wgs84ToGcj02(latitude, longitude); // 手动转换

  setLocation({
    latitude: gcjCoords.lat,
    longitude: gcjCoords.lng,
  });
}, []);
```

#### 替换方案 (react-native-amap-geolocation)

```typescript
// frontend/app/create-capsule.tsx
import { Platform } from 'react-native';
import { init, Geolocation } from 'react-native-amap-geolocation';
import Constants from 'expo-constants';

// 获取高德 Key（与地图使用相同的 Key）
const gaodeAndroidKey = Constants.expoConfig?.extra?.gaodeAndroidKey || '';
const gaodeIosKey = Constants.expoConfig?.extra?.gaodeIosKey || '';

// 初始化（只需调用一次，建议在 app 启动时）
if (Platform.OS !== 'web') {
  init({
    android: gaodeAndroidKey,
    ios: gaodeIosKey,
  });
}

const getCurrentLocation = useCallback(() => {
  return new Promise((resolve, reject) => {
    Geolocation.getCurrentPosition(
      ({ coords }) => {
        // coords 直接是 GCJ-02 坐标，无需转换！
        setLocation({
          latitude: coords.latitude,
          longitude: coords.longitude,
        });
        resolve(coords);
      },
      (error) => {
        setLocationError(`定位失败: ${error.message}`);
        reject(error);
      }
    );
  });
}, []);
```

### 迁移步骤

1. **Android**：无需额外配置，`react-native-amap-geolocation` 已通过 autolinking 自动链接
2. **iOS**：
   ```bash
   npx expo prebuild --platform ios
   cd ios && pod install
   ```
3. **初始化位置**：建议在 `app/_layout.tsx` 中统一初始化（与地图SDK一起）
4. **替换代码**：修改 `create-capsule.tsx` 使用新API
5. **删除冗余**：可考虑移除 `wgs84ToGcj02` 转换（如果不再需要）

### 结论

**可行性：高** ✅

- 所有依赖和配置已就位
- 代码改动量小（约20行）
- 不会与现有地图SDK冲突
- 定位精度在中国境内会显著提升

### 下一步行动

- [ ] 在 `_layout.tsx` 中添加高德定位SDK初始化
- [ ] 修改 `create-capsule.tsx` 替换 expo-location
- [ ] 运行 `npx expo prebuild` 生成 iOS 原生代码
- [ ] 测试 Android 和 iOS 定位功能
