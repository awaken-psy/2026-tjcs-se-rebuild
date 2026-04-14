import React, { useEffect, useRef, useCallback, useState } from 'react';
import { View, StyleSheet, ActivityIndicator, Platform, Text, NativeSyntheticEvent } from 'react-native';
import { MapView, Marker, HeatMap, AMapSdk, Cluster } from 'react-native-amap3d';
import type { CameraPosition, LatLng } from 'react-native-amap3d';
import Constants from 'expo-constants';
import { FAB } from 'react-native-paper';
import BottomSheet from '@gorhom/bottom-sheet';
import { GestureHandlerRootView } from 'react-native-gesture-handler';

import { useMapStore } from '../../src/stores/mapStore';
import { getMapCapsules, getHeatmap } from '../../src/api/map';
import { FilterBar } from '../../src/components/FilterBar';
import { CapsuleBottomSheet } from '../../src/components/CapsuleBottomSheet';
import { MapPin } from '../../src/components/MapPin';
import { wgs84ToGcj02 } from '../../src/utils/coords';
import { MapCapsule } from '../../src/types';

// Define CameraEvent locally since it's not exported
interface CameraEvent {
  cameraPosition: CameraPosition;
  latLngBounds: {
    southwest: LatLng;
    northeast: LatLng;
  };
}

// Initialize AMap SDK with platform-specific keys (per D-07)
const gaodeAndroidKey = Constants.expoConfig?.extra?.gaodeAndroidKey || '';
const gaodeIosKey = Constants.expoConfig?.extra?.gaodeIosKey || '';

if (gaodeAndroidKey || gaodeIosKey) {
  AMapSdk.init(
    Platform.select({
      android: gaodeAndroidKey,
      ios: gaodeIosKey,
    }) || ''
  );
}

export default function MapScreen() {
  const bottomSheetRef = useRef<any>(null);
  const mapViewRef = useRef<MapView>(null);
  const [isMapReady, setIsMapReady] = useState(false);

  const {
    viewport, capsules, heatmapPoints, heatmapVisible, filters,
    setCapsules, selectCapsule, setHeatmapPoints, toggleHeatmap,
    setViewport, setLoading, isLoading, clearSelection,
  } = useMapStore();

  // Fetch capsules when viewport changes
  const fetchCapsules = useCallback(async () => {
    setLoading(true);
    try {
      const sw_lat = viewport.latitude - viewport.latitudeDelta / 2;
      const sw_lng = viewport.longitude - viewport.longitudeDelta / 2;
      const ne_lat = viewport.latitude + viewport.latitudeDelta / 2;
      const ne_lng = viewport.longitude + viewport.longitudeDelta / 2;

      const tags = filters.tags.length > 0 ? filters.tags.join(',') : undefined;

      const data = await getMapCapsules({
        sw_lat, sw_lng, ne_lat, ne_lng,
        zoom: Math.round(15 - Math.log2(viewport.latitudeDelta * 100)), // Approximate zoom
        tags,
        status: filters.status || undefined,
      });
      setCapsules(data.capsules);
    } catch (error) {
      console.error('Failed to fetch map capsules:', error);
    } finally {
      setLoading(false);
    }
  }, [viewport, filters]);

  // Fetch heatmap when toggled visible
  useEffect(() => {
    if (heatmapVisible && heatmapPoints.length === 0) {
      getHeatmap().then(data => setHeatmapPoints(data.points)).catch(console.error);
    }
  }, [heatmapVisible]);

  // Initial fetch
  useEffect(() => {
    if (isMapReady) {
      fetchCapsules();
    }
  }, [fetchCapsules, isMapReady]);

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

  // Check if API keys are configured
  const hasValidKey = (Platform.OS === 'android' && gaodeAndroidKey && gaodeAndroidKey !== 'YOUR_ANDROID_KEY') ||
                      (Platform.OS === 'ios' && gaodeIosKey && gaodeIosKey !== 'YOUR_IOS_KEY');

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

  return (
    <GestureHandlerRootView style={styles.container}>
      <FilterBar />

      {isLoading && (
        <ActivityIndicator size="large" style={styles.loading} color="#2196F3" />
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
        onCameraIdle={handleCameraIdle}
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

        {/* Heatmap overlay (D-23) */}
        {heatmapVisible && heatmapPoints.length > 0 && (
          <HeatMap
            data={heatmapPoints.map(p => ({
              latitude: p.lat,
              longitude: p.lng,
            }))}
            radius={20}
            opacity={0.6}
          />
        )}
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
