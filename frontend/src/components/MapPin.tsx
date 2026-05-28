import React from 'react';
import { Platform } from 'react-native';
import { MapCapsule } from '../types';
import { wgs84ToGcj02, gcj02ToWgs84 } from '../utils/coords';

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
  if (Platform.OS === 'web' || !Marker) {
    return null;
  }

  const gcjCoords = wgs84ToGcj02(capsule.latitude, capsule.longitude);

  return (
    <Marker
      position={{
        latitude: gcjCoords.lat,
        longitude: gcjCoords.lng,
      }}
      title={capsule.title}
      onPress={() => onPress(capsule)}
    />
  );
}

// Find nearest capsule to a GCJ-02 lat/lng point (what the map returns)
export function findNearestCapsule(
  capsules: MapCapsule[],
  lat: number,
  lng: number,
  maxDistanceKm: number = 2
): MapCapsule | null {
  let nearest: MapCapsule | null = null;
  let minDist = Infinity;

  for (const c of capsules) {
    const gcj = wgs84ToGcj02(c.latitude, c.longitude);
    const dLat = gcj.lat - lat;
    const dLng = gcj.lng - lng;
    const dist = Math.sqrt(dLat * dLat + dLng * dLng) * 111;
    if (dist < minDist) {
      minDist = dist;
      nearest = c;
    }
  }

  return minDist <= maxDistanceKm ? nearest : null;
}
