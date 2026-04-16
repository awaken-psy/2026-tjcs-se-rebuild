import React, { useEffect, useRef, useCallback, useState } from 'react';
import { View, StyleSheet, ActivityIndicator, Platform, Text, NativeSyntheticEvent } from 'react-native';
import Constants from 'expo-constants';
import { FAB } from 'react-native-paper';
import BottomSheet from '@gorhom/bottom-sheet';
import { GestureHandlerRootView } from 'react-native-gesture-handler';

import { useMapStore } from '../../src/stores/mapStore';
import { useAuthStore } from '../../src/stores/authStore';
import { getMapCapsules, getHeatmap } from '../../src/api/map';
import { FilterBar } from '../../src/components/FilterBar';
import { CapsuleBottomSheet } from '../../src/components/CapsuleBottomSheet';
import { MapPin } from '../../src/components/MapPin';
import { wgs84ToGcj02 } from '../../src/utils/coords';
import { MapCapsule } from '../../src/types';

// Platform-specific imports - only import react-native-amap3d on native platforms
let MapView: any = null;
let Circle: any = null;
let AMapSdk: any = null;
let CameraPosition: any = null;
let LatLng: any = null;

if (Platform.OS !== 'web') {
  const amap = require('react-native-amap3d');
  MapView = amap.MapView;
  Circle = amap.Circle;
  AMapSdk = amap.AMapSdk;
  CameraPosition = amap.CameraPosition;
  LatLng = amap.LatLng;
}

// Define CameraEvent locally since it's not exported
interface CameraEvent {
  cameraPosition: any;
  latLngBounds: {
    southwest: any;
    northeast: any;
  };
}

// Get API keys from config
const gaodeAndroidKey = Constants.expoConfig?.extra?.gaodeAndroidKey || '';
const gaodeIosKey = Constants.expoConfig?.extra?.gaodeIosKey || '';

// Check if we have valid keys (not placeholder values) and not on web
const hasValidKey =
  Platform.OS !== 'web' &&
  ((Platform.OS === 'android' && gaodeAndroidKey && gaodeAndroidKey !== 'YOUR_ANDROID_KEY') ||
   (Platform.OS === 'ios' && gaodeIosKey && gaodeIosKey !== 'YOUR_IOS_KEY'));

// Initialize AMap SDK with platform-specific key (only on native platforms)
if (hasValidKey && AMapSdk && AMapSdk.init) {
  AMapSdk.init(
    Platform.select({
      android: gaodeAndroidKey,
      ios: gaodeIosKey,
    }) || ''
  );
}

export default function MapScreen() {
  const bottomSheetRef = useRef<any>(null);
  const mapViewRef = useRef<any>(null);
  const [isMapReady, setIsMapReady] = useState(false);

  const {
    viewport, capsules, heatmapPoints, heatmapVisible, filters,
    setCapsules, selectCapsule, setHeatmapPoints, toggleHeatmap,
    setViewport, setLoading, isLoading, clearSelection,
  } = useMapStore();

  // Get auth state to prevent API calls when not authenticated
  const { isAuthenticated } = useAuthStore();

  // Fetch capsules when filters change or map loads
  const fetchCapsules = useCallback(async () => {
    const maxSpan = 0.1;
    const latDelta = Math.min(viewport.latitudeDelta, maxSpan);
    const lngDelta = Math.min(viewport.longitudeDelta, maxSpan);

    const sw_lat = viewport.latitude - latDelta / 2;
    const sw_lng = viewport.longitude - lngDelta / 2;
    const ne_lat = viewport.latitude + latDelta / 2;
    const ne_lng = viewport.longitude + lngDelta / 2;

    // Debug: Log bbox parameters
    console.log('[MapScreen] fetchCapsules called:', {
      viewport,
      bbox: { sw_lat, sw_lng, ne_lat, ne_lng },
      filters,
      isAuthenticated,
    });

    setLoading(true);
    try {
      const tags = filters.tags.length > 0 ? filters.tags.join(',') : undefined;

      const data = await getMapCapsules({
        sw_lat, sw_lng, ne_lat, ne_lng,
        zoom: Math.round(15 - Math.log2(latDelta * 100)),
        tags,
        status: filters.status || undefined,
      });

      // Debug: Log API response
      console.log('[MapScreen] API response:', {
        capsulesCount: data.capsules.length,
        total: data.total,
        capsules: data.capsules.map((c: MapCapsule) => ({
          id: c.id,
          title: c.title,
          lat: c.latitude,
          lng: c.longitude,
          status: c.status,
        })),
      });

      setCapsules(data.capsules);
    } catch (error) {
      console.error('[MapScreen] Failed to fetch map capsules:', error);
    } finally {
      setLoading(false);
    }
  }, [viewport, filters]);

  // Fetch heatmap when toggled visible
  useEffect(() => {
    if (heatmapVisible && heatmapPoints.length === 0) {
      getHeatmap().then(data => setHeatmapPoints(data.points || [])).catch(console.error);
    }
  }, [heatmapVisible]);

  // Fetch on map load or filter change (only if authenticated)
  useEffect(() => {
    if (isMapReady && isAuthenticated) {
      fetchCapsules();
    }
  }, [fetchCapsules, isMapReady, isAuthenticated]);

  const handlePinPress = (capsule: MapCapsule) => {
    selectCapsule(capsule);
    bottomSheetRef.current?.snapToIndex(0);
  };

  const handleCameraIdle = (event: NativeSyntheticEvent<CameraEvent>) => {
    const { cameraPosition, latLngBounds } = event.nativeEvent;
    // Calculate latitudeDelta from zoom level (approximate)
    const latitudeDelta = Math.pow(2, 15 - (cameraPosition.zoom || 15)) / 100;
    setViewport({
      latitude: cameraPosition.target?.latitude || viewport.latitude,
      longitude: cameraPosition.target?.longitude || viewport.longitude,
      latitudeDelta: latitudeDelta,
      longitudeDelta: latitudeDelta * 1.5,
    });
  };

  // Check if running in Expo Go or missing valid keys
  if (!hasValidKey) {
    return (
      <View style={styles.container}>
        <FilterBar />
        <View style={styles.placeholder}>
          <Text style={styles.placeholderTitle}>Map View</Text>
          <Text style={styles.placeholderText}>
            Configure Gaode API keys in app.json to enable the map.
          </Text>
          <Text style={styles.placeholderHint}>
            Add your Android and iOS keys to extra.gaodeAndroidKey and extra.gaodeIosKey
          </Text>
        </View>
      </View>
    );
  }

  // Web platform placeholder
  if (Platform.OS === 'web') {
    return (
      <GestureHandlerRootView style={styles.container}>
        <FilterBar />
        <View style={styles.placeholder}>
          <Text style={styles.placeholderTitle}>地图功能</Text>
          <Text style={styles.placeholderText}>地图组件在 Web 平台上不可用</Text>
          <Text style={styles.placeholderHint}>请使用 Android 或 iOS 应用查看地图</Text>
        </View>
        <CapsuleBottomSheet bottomSheetRef={bottomSheetRef} />
      </GestureHandlerRootView>
    );
  }

  return (
    <GestureHandlerRootView style={styles.container}>
      <FilterBar />

      {isLoading && (
        <ActivityIndicator size="large" style={styles.loading} color="#2f95dc" />
      )}

      <MapView
        ref={mapViewRef}
        style={styles.map}
        initialCameraPosition={{
          target: {
            latitude: viewport.latitude,
            longitude: viewport.longitude,
          },
          zoom: 15,
        }}
        onLoad={() => setIsMapReady(true)}
        myLocationEnabled
        scaleControlsEnabled
        zoomControlsEnabled={false}
      >
        {/* Markers for capsules */}
        {capsules.map(capsule => (
          <MapPin
            key={capsule.id}
            capsule={capsule}
            onPress={handlePinPress}
          />
        ))}

        {/* Heatmap overlay (D-23) - using circles to simulate density */}
        {heatmapVisible && heatmapPoints.length > 0 && heatmapPoints.map((p, i) => {
          const gcj = wgs84ToGcj02(p.lat, p.lng);
          const intensity = p.intensity || 1;
          const color = intensity > 0.7 ? '#ff0000' : intensity > 0.4 ? '#ffaa00' : '#00cc00';
          return (
            <Circle
              key={`heat-${i}`}
              center={{ latitude: gcj.lat, longitude: gcj.lng }}
              radius={200 * intensity}
              strokeWidth={0}
              fillColor={color}
              opacity={0.4}
            />
          );
        })}
      </MapView>

      {/* Heatmap toggle button (D-23) */}
      <FAB
        icon={heatmapVisible ? 'map' : 'fire'}
        style={styles.fab}
        onPress={toggleHeatmap}
        label={heatmapVisible ? 'Hide Heatmap' : undefined}
      />

      {/* Bottom sheet for pin details (D-15) */}
      <CapsuleBottomSheet bottomSheetRef={bottomSheetRef} />
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  loading: { position: 'absolute', top: 80, left: 0, right: 0, zIndex: 10 },
  map: { flex: 1 },
  fab: { position: 'absolute', bottom: 24, right: 16 },
  placeholder: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  placeholderTitle: { fontSize: 24, fontWeight: 'bold', marginBottom: 16 },
  placeholderText: { fontSize: 14, color: '#666', textAlign: 'center', marginBottom: 8 },
  placeholderHint: { fontSize: 12, color: '#999', textAlign: 'center' },
});
