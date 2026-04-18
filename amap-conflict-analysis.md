# 高德地图 SDK 冲突问题分析

## 问题概述

在项目中需要同时使用高德地图显示 (`react-native-amap3d`) 和高德定位 (`react-native-amap-geolocation`)，但这两个包存在依赖冲突：

- `react-native-amap3d` 依赖 `com.amap.api:3dmap:9.6.0`
- `react-native-amap-geolocation` 依赖 `com.amap.api:location:6.2.0`

**关键问题**：`3dmap-9.6.0` 内部已经包含了 `com.amap.api.location.*` 和 `com.amap.api.fence.*` 包中的所有类，与 `location-6.2.0` 中的类完全重复。

## 错误信息

### 编译阶段错误
```
Duplicate class com.amap.api.location.AMapLocation found in modules 
  3dmap-9.6.0.jar -> 3dmap-9.6.0 (com.amap.api:3dmap:9.6.0) and 
  location-6.2.0.jar -> location-6.2.0 (com.amap.api:location:6.2.0)
```

### DEX 合并阶段错误
```
Caused by: com.android.tools.r8.CompilationFailedException: Compilation failed to complete, 
Type com.amap.api.location.AMapLocationListener is defined multiple times:
  C:\Users\awaken\.gradle\caches\8.14.3\transforms\dd54c453f121981111b236c6b487f5bc\transformed\3dmap-9.6.0\3dmap-9.6.0_dex\classes.dex, 
  C:\Users\awaken\.gradle\caches\8.14.3\transforms\efce237be3c7ec5ee652a90bc5b612ea\transformed\location-6.2.0\location-6.2.0_dex\classes.dex
```

## 已尝试的解决方案（均失败）

### 1. packagingOptions.pickFirst
在 `android/app/build.gradle` 中配置：
```gradle
packagingOptions {
    pickFirst '**/com/amap/api/location/**'
    pickFirst '**/com/amap/api/fence/**'
}
```

**结果**：无效。`packagingOptions` 只在最终的 APK 打包阶段生效，而重复类检查发生在更早的编译和 DEX 合并阶段。

### 2. gradle.properties 配置
在 `android/gradle.properties` 中配置：
```properties
android.packagingOptions.pickFirsts=**/com/amap/api/location/**,**/com/amap/api/fence/**
```

**结果**：无效。同样原因，配置在打包阶段才生效。

### 3. ProGuard 规则
在 `android/app/proguard-rules.pro` 中添加：
```proguard
-dontwarn com.amap.api.location.**
-dontwarn com.amap.api.fence.**
```

**结果**：无效。ProGuard 规则只在 release 构建时应用，且不影响 DEX 合并的重复类检查。

### 4. 禁用 checkDebugDuplicateClasses 任务
在 `android/build.gradle` 中：
```gradle
allprojects {
  afterEvaluate {
    tasks.withType(com.android.build.gradle.internal.tasks.CheckDuplicateClassesTask.class).configureEach {
      enabled = false
    }
  }
}
```

**结果**：无效。类路径可能不正确，或者任务类型识别有问题。

### 5. 配置 android.disableDuplicateClassesCheck
在 `android/gradle.properties` 中：
```properties
android.disableDuplicateClassesCheck=true
```

**结果**：无效。这个属性不是 Android Gradle Plugin 的标准配置。

## 问题根源分析

1. **DEX 格式限制**：Android 的 DEX 格式要求每个类在最终的 DEX 文件中只能出现一次
2. **编译时冲突**：R8/D8 在将每个模块的 JAR 文件转换为 DEX 时，发现相同的类出现在两个 JAR 中
3. **任务执行顺序**：
   - 编译 Java 代码 → 生成 JAR
   - R8/D8 转换 JAR → DEX
   - `checkDebugDuplicateClasses` 检查 DEX 文件中的重复类 ← **错误发生在这里**
   - `mergeDex` 合并多个 DEX 文件 ← **错误也发生在这里**
   - `packagingOptions` 打包 APK ← **这些配置太晚了，无法解决上述问题**

## 可能的解决方案方向

### 方案 1：使用 react-native-amap3d 的 onLocation 事件
`react-native-amap3d` 提供了 `onLocation` 事件，可以获取定位数据。

**优点**：
- 不需要额外的依赖包
- 避免重复类问题

**缺点**：
- `onLocation` 事件需要用户在地图上点击定位按钮才会触发
- 不适合在非地图页面（如 create-capsule）主动获取定位
- API 使用方式不够直接

**代码示例**：
```tsx
import { MapView } from 'react-native-amap3d';

<MapView
  onLocation={(event) => {
    console.log('Location:', event.nativeEvent);
    setLatitude(event.nativeEvent.latitude);
    setLongitude(event.nativeEvent.longitude);
  }}
/>
```

### 方案 2：修改 react-native-amap3d 源码排除 location/fence 类
从 `react-native-amap3d` 的 Android 构建配置中排除重复的类：

```gradle
// 在 node_modules/react-native-amap3d/lib/android/build.gradle 中
android {
    packagingOptions {
        exclude 'com/amap/api/location/**'
        exclude 'com/amap/api/fence/**'
    }
}
```

**优点**：
- 保留两个包的功能
- 从源头解决重复问题

**缺点**：
- 需要修改第三方包的源码
- 每次更新包时需要重新应用修改
- 维护成本高

### 方案 3：寻找不依赖 AMap SDK 的定位方案
使用其他不与高德地图冲突的定位方案：

- `@react-native-community/geolocation`（基于 Android 原生定位）
- 其他第三方定位服务

**优点**：
- 彻底解决冲突问题

**缺点**：
- 需要额外集成工作
- 可能与高德地图的坐标系不一致
- 需要处理 WGS84 → GCJ-02 的坐标转换

### 方案 4：只使用高德定位，不用高德地图（反向方案）
如果定位是核心需求，可以考虑：

1. 移除 `react-native-amap3d`
2. 使用其他地图方案（如 Google Maps、OpenStreetMap 等）
3. 保留 `react-native-amap-geolocation` 用于定位

**优点**：
- 彻底解决冲突

**缺点**：
- 失去高德地图
- 需要重新实现地图功能
- 工作量巨大

### 方案 5：等待 react-native-amap3d 作者更新
联系 `react-native-amap3d` 的作者，询问：
1. 是否有计划支持单独的定位模块
2. 是否可以提供排除 location/fence 类的配置选项

## 推荐方案

根据当前需求和项目状况，推荐按优先级尝试：

1. **首选：方案 3（寻找不冲突的定位方案）**
   - 使用 `@react-native-community/geolocation` 或其他定位方案
   - 坐标系问题可以通过工具类转换

2. **次选：方案 1（使用 onLocation 事件）**
   - 如果必须在 create-capsule 页面主动获取定位
   - 可以考虑在页面内临时嵌入一个隐藏的 MapView 组件来触发定位

3. **备选：方案 2（修改源码）**
   - 作为最后手段，可以考虑 fork `react-native-amap3d` 并创建不包含 location/fence 的版本

## 技术细节

### 相关文件
- `node_modules/react-native-amap3d/lib/android/build.gradle`
- `android/app/build.gradle`
- `android/gradle.properties`

### 依赖冲突的类列表
```
com.amap.api.location.AMapLocation
com.amap.api.location.AMapLocationClient
com.amap.api.location.AMapLocationClientOption
com.amap.api.location.AMapLocationQualityReport
com.amap.api.location.APSService
com.amap.api.location.CoordUtil
com.amap.api.location.CoordinateConverter
com.amap.api.location.DPoint
com.amap.api.location.UmidtokenInfo
com.amap.api.fence.GeoFence
com.amap.api.fence.GeoFenceClient
com.amap.api.fence.GeoFenceListener
com.amap.api.fence.DistrictItem
com.amap.api.fence.PoiItem
```

### 当前项目配置
- Expo SDK 54.0.33
- React Native 0.81.5
- Android Gradle Plugin 8.14.3
- Target SDK 36
- Min SDK 24
