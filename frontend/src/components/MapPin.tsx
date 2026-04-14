import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Marker } from 'react-native-amap3d';
import { MapCapsule } from '../types';
import { wgs84ToGcj02 } from '../utils/coords';

interface MapPinProps {
  capsule: MapCapsule;
  onPress: (capsule: MapCapsule) => void;
}

export function MapPin({ capsule, onPress }: MapPinProps) {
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
