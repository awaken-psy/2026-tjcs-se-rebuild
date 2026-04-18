---
created: 2026-04-18T13:22:03.103Z
title: 高德定位SDK替换expo-location可行性研究
area: ui
files:
  - frontend/app/create-capsule.tsx
  - frontend/src/utils/coords.ts
  - frontend/app/(tabs)/index.tsx:43-60
status: archived
resolution: rejected
archived_date: 2026-04-18
---

## Problem

当前 `create-capsule.tsx` 使用 `expo-location` (原生GPS) 进行定位，然后通过 `wgs84ToGcj02` 手动转换为 GCJ-02 坐标。用户希望改用高德SDK进行定位，因为：

1. 高德定位在中国境内更准确
2. 直接返回 GCJ-02 坐标，无需手动转换
3. 用户已确认高德带地图渲染的SDK (`react-native-amap3d`) 会有路由导航问题

用户需要一个**纯定位SDK**（不包含地图渲染），研究替换的可行性。

## Research Findings

### 已发现的纯定位SDK

项目中**已安装**：`react-native-amap-geolocation` v1.2.3

- 官方说明："注意：该项目目前只维护，不加新功能"
- 支持 Android + iOS
- 提供 Web 标准 Geolocation API 接口
- **纯定位模块，不含地图渲染** ✓
- 直接返回 GCJ-02 坐标（无需转换）

### 技术可行性分析

经过研究和实际测试，发现以下问题：

#### 核心冲突：Android DEX 合并失败

**问题根源**：
- `react-native-amap3d` 依赖 `com.amap.api:3dmap:9.6.0`
- `react-native-amap-geolocation` 依赖 `com.amap.api:location:6.2.0`
- `3dmap:9.6.0` JAR 包内部**已包含** `com.amap.api.location` 包的所有类
- `location:6.2.0` 也包含相同的类

这导致 DEX 合并阶段出现重复类错误：
```
Type com.amap.api.location.AMapLocationListener is defined multiple times:
  - 3dmap-9.6.0_dex/classes.dex
  - location-6.2.0_dex/classes.dex
```

#### 尝试过的解决方案（均失败）

| 方案 | 描述 | 结果 |
|------|------|------|
| `exclude` 依赖排除 | 在 `3dmap` 依赖中 `exclude module: 'location'` | ❌ 无效 - `3dmap` JAR 内部已包含类，不是传递依赖 |
| `pickFirst` 打包选项 | `packagingOptions.pickFirst '**/com/amap/api/location/**'` | ❌ 无效 - 只对 APK 打包阶段有效，不影响 DEX 合并 |
| 修改 `3dmap` 依赖 | 从 `3dmap` 中排除 location 模块 | ❌ 无效 - JAR 包内部类无法通过 Gradle 排除 |
| 移除 `location` 依赖 | 只保留 `3dmap` | ❌ 无效 - `react-native-amap-geolocation` Java 代码依赖 location 包 |

#### 为什么无法解决

1. **JAR 内部包含类**：`3dmap:9.6.0` 不是通过 Maven 依赖传递引入定位类，而是直接把类打包进 JAR
2. **Gradle 排除限制**：`exclude` 只能排除传递依赖，无法排除 JAR 内部已存在的类
3. **DEX 合并不可配置**：Android Gradle Plugin 的 DEX 合并阶段不支持 `pickFirst` 策略

## Decision: 回退到 expo-location

**选择保留当前方案**：`expo-location` + `wgs84ToGcj02` 坐标转换

### 决策理由

| 因素 | 分析 |
|------|------|
| **兼容性** | `react-native-amap3d` 和 `react-native-amap-geolocation` 在 Android 上根本不兼容，无解 |
| **功能需求** | 地图渲染功能已在使用，不能放弃 |
| **替代方案** | `expo-location` + 手动坐标转换是可行的替代方案 |
| **精度** | 虽然 GPS 定位在中国境内精度稍低，但通过坐标转换可以与高德地图正确配合 |

### 当前方案的优缺点

**优点**：
- ✅ 与 `react-native-amap3d` 无冲突
- ✅ Expo 官方支持，稳定可靠
- ✅ 跨平台一致性好

**缺点**：
- ⚠️ 中国境内 GPS 定位精度略低于高德定位
- ⚠️ 需要手动进行 WGS84→GCJ-02 坐标转换

### 代码位置

- 定位实现：`frontend/app/create-capsule.tsx`
- 坐标转换工具：`frontend/src/utils/coords.ts`

```typescript
// 当前工作流程
const position = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
const gcjCoords = wgs84ToGcj02(latitude, longitude); // WGS84 → GCJ-02
```

## Future Considerations

如果未来需要更高的中国境内定位精度，可以考虑：

1. **等待上游修复**：高德官方可能发布不包含定位类的地图 SDK
2. **使用原生模块**：自己封装高德定位 API，避免依赖冲突
3. **分离应用**：定位和地图功能分离到不同应用（不推荐）

## Commits

- 研究：`761ddf6` - docs: complete feasibility research
- 尝试实施：`a996c1b` - feat: replace expo-location with AMap Geolocation SDK
- 发现冲突：`19b9013` - fix: resolve AMap SDK duplicate class conflict
- 再次尝试：`d101198` - fix: resolve AMap SDK duplicate class conflict (correct approach)
- 回退：`1c4b828` - Revert all changes
- 清理：`5d443df` - revert: remove unused amap-geolocation patch
