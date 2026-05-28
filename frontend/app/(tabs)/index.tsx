import React, { useEffect, useRef, useCallback, useState } from 'react';
import { View, StyleSheet, ActivityIndicator, Platform, Text, NativeSyntheticEvent } from 'react-native';
import Constants from 'expo-constants';
import BottomSheet from '@gorhom/bottom-sheet';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { useRouter } from 'expo-router';

import { useMapStore } from '../../src/stores/mapStore';
import { useAuthStore } from '../../src/stores/authStore';
import { getMapCapsules } from '../../src/api/map';
import { FilterBar } from '../../src/components/FilterBar';
import { CapsuleBottomSheet } from '../../src/components/CapsuleBottomSheet';
import { MapPin, findNearestCapsule } from '../../src/components/MapPin';
import { MapCapsule } from '../../src/types';

// Platform-specific imports - only import react-native-amap3d on native platforms
let MapView: any = null;
let AMapSdk: any = null;
let CameraPosition: any = null;
let LatLng: any = null;

if (Platform.OS !== 'web') {
  const amap = require('react-native-amap3d');
  MapView = amap.MapView;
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

// Get API keys from env (runtime) or prebuild config (fallback)
const gaodeAndroidKey = process.env.EXPO_PUBLIC_GAODE_ANDROID_KEY || Constants.expoConfig?.extra?.gaodeAndroidKey || '';
const gaodeIosKey = process.env.EXPO_PUBLIC_GAODE_IOS_KEY || Constants.expoConfig?.extra?.gaodeIosKey || '';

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
  const router = useRouter();
  const bottomSheetRef = useRef<any>(null);
  const mapViewRef = useRef<any>(null);
  const [isMapReady, setIsMapReady] = useState(false);

  const {
    viewport, capsules, filters,
    setCapsules, selectCapsule,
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

    setLoading(true);
    try {
      const tags = filters.tags.length > 0 ? filters.tags.join(',') : undefined;

      const data = await getMapCapsules({
        sw_lat, sw_lng, ne_lat, ne_lng,
        zoom: Math.round(15 - Math.log2(latDelta * 100)),
        tags,
        status: filters.status || undefined,
      });

      setCapsules(data.capsules);
    } catch (error) {
      console.error('[MapScreen] Failed to fetch map capsules:', error);
    } finally {
      setLoading(false);
    }
  }, [viewport, filters]);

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

  const handleMapPress = (event: NativeSyntheticEvent<any>) => {
    const { latitude, longitude } = event.nativeEvent;
    if (!latitude) return;
    const nearest = findNearestCapsule(capsules, latitude, longitude);
    console.log('[MapScreen] Map pressed:', latitude, longitude, 'nearest:', nearest?.id, nearest?.title);
    if (nearest) {
      selectCapsule(nearest);
      bottomSheetRef.current?.snapToIndex(0);
    }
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
        onPress={handleMapPress}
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
      </MapView>

      {/* Bottom sheet for pin details (D-15) */}
      <CapsuleBottomSheet
        bottomSheetRef={bottomSheetRef}
        onOpenCapsule={(capsuleId) => {
          router.push({ pathname: '/capsule/[id]', params: { id: String(capsuleId) } });
        }}
      />
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  loading: { position: 'absolute', top: 80, left: 0, right: 0, zIndex: 10 },
  map: { flex: 1 },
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
