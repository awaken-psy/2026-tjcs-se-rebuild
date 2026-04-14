import React from 'react';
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

  // Pin color based on status (D-14: Claude discretion)
  // Green for unlocked, Orange for locked/published
  const color = capsule.status === 'unlocked' ? '#4CAF50' : '#FF9800';

  return (
    <Marker
      coordinate={{
        latitude: gcjCoords.lat,
        longitude: gcjCoords.lng,
      }}
      title={capsule.title}
      color={color}
      onPress={() => onPress(capsule)}
    />
  );
}
