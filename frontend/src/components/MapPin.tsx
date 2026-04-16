import React from 'react';
import { View, Text, StyleSheet, Platform } from 'react-native';
import { MapCapsule } from '../types';
import { wgs84ToGcj02 } from '../utils/coords';

// Platform-specific imports - only import Marker on native platforms
let Marker: any = null;

if (Platform.OS !== 'web') {
  const amap = require('react-native-amap3d');
  Marker = amap.Marker;
}

interface MapPinProps {
  capsule: MapCapsule;
  onPress: (capsule: MapCapsule) => void;
}

export function MapPin({ capsule, onPress }: MapPinProps) {
  // Return null on web platform
  if (Platform.OS === 'web' || !Marker) {
    return null;
  }

  // Convert WGS84 (backend) to GCJ-02 (Gaode)
  const gcjCoords = wgs84ToGcj02(capsule.latitude, capsule.longitude);

  // Pin color based on status (per UI-SPEC Phase 7)
  // Primary (#2f95dc) for unlocked, Secondary (gray) for locked
  const color = capsule.status === 'unlocked' ? '#2f95dc' : '#9E9E9E';

  return (
    <Marker
      position={{
        latitude: gcjCoords.lat,
        longitude: gcjCoords.lng,
      }}
      onPress={() => onPress(capsule)}
    >
      <View style={[styles.marker, { backgroundColor: color }]}>
        <Text style={styles.markerText} numberOfLines={1}>
          {capsule.title.slice(0, 8)}
        </Text>
      </View>
    </Marker>
  );
}

const styles = StyleSheet.create({
  marker: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
  markerText: {
    color: '#fff',
    fontSize: 10,
    fontWeight: 'bold',
  },
});
