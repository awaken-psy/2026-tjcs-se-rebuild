import Constants from 'expo-constants';
import * as Location from 'expo-location';
import { useRouter } from 'expo-router';
import React, { useCallback, useRef, useState } from 'react';
import {
  Alert,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
  NativeSyntheticEvent,
} from 'react-native';
import { Button, HelperText, Snackbar } from 'react-native-paper';
import { CapsuleVisibility, UnlockType, createCapsule } from '../src/api/capsules';
import { wgs84ToGcj02 } from '../src/utils/coords';

// Define CameraEvent locally since it's not exported
interface CameraEvent {
  cameraPosition: any;
  latLngBounds: {
    southwest: any;
    northeast: any;
  };
}

// Platform-specific imports - only import react-native-amap3d on native platforms
let MapView: any = null;
let AMapSdk: any = null;
let CameraPosition: any = null;
let Marker: any = null;

if (Platform.OS !== 'web') {
  try {
    const amap = require('react-native-amap3d');
    MapView = amap.MapView;
    AMapSdk = amap.AMapSdk;
    CameraPosition = amap.CameraPosition;
    Marker = amap.Marker;
  } catch (e) {
    console.log('AMap not available:', e);
  }
}

// Get API keys from config (reused from map page)
const gaodeAndroidKey = Constants.expoConfig?.extra?.gaodeAndroidKey || '';
const gaodeIosKey = Constants.expoConfig?.extra?.gaodeIosKey || '';

// Check if we have valid keys (not placeholder values) and not on web
const hasValidKey =
  Platform.OS !== 'web' &&
  ((Platform.OS === 'android' && gaodeAndroidKey && gaodeAndroidKey !== 'YOUR_ANDROID_KEY') ||
   (Platform.OS === 'ios' && gaodeIosKey && gaodeIosKey !== 'YOUR_IOS_KEY'));

// Initialize AMap SDK with platform-specific key (only on native platforms) - reused from map page
if (hasValidKey && AMapSdk && AMapSdk.init) {
  AMapSdk.init(
    Platform.select({
      android: gaodeAndroidKey,
      ios: gaodeIosKey,
    }) || ''
  );
}

interface LocationCoords {
  latitude: number;
  longitude: number;
}

export default function CreateCapsuleScreen() {
  const router = useRouter();

  // Default location: Tongji University Jiading Campus (in GCJ-02 format)
  const defaultLocation: LocationCoords = { latitude: 31.2844, longitude: 121.2147 };

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [location, setLocation] = useState<LocationCoords>(defaultLocation);
  const [locationError, setLocationError] = useState('');
  const [isLocating, setIsLocating] = useState(false);
  const [loading, setLoading] = useState(false);
  const [snackbarVisible, setSnackbarVisible] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');

  // Form state
  const [titleError, setTitleError] = useState('');
  const [contentError, setContentError] = useState('');
  const [unlockType, setUnlockType] = useState<UnlockType>('none');
  const [visibility, setVisibility] = useState<CapsuleVisibility>('private');
  const [unlockAt, setUnlockAt] = useState('');
  const [geofenceRadius, setGeofenceRadius] = useState('100');
  const [tags, setTags] = useState('');

  // Hidden MapView ref for AMap SDK initialization (reused from map page pattern)
  const hiddenMapViewRef = useRef<any>(null);
  const visibleMapViewRef = useRef<any>(null);

  // Handle map press to set location
  const handleMapPress = useCallback((event: any) => {
    const { latitude, longitude } = event.nativeEvent;
    setLocation({ latitude, longitude });
  }, []);

  // Handle marker drag end to update location
  const handleMarkerDragEnd = useCallback((event: NativeSyntheticEvent<any>) => {
    const { latitude, longitude } = event.nativeEvent;
    setLocation({ latitude, longitude });
  }, []);

  // Get current location using Expo Location API
  const getCurrentLocation = useCallback(async () => {
    if (Platform.OS === 'web') {
      setLocationError('Location not available on web');
      return;
    }

    setIsLocating(true);
    setLocationError('');

    try {
      // Check location permissions
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        setLocationError('Location permission not granted');
        setIsLocating(false);
        return;
      }

      // Get current position with timeout
      const position = await Promise.race([
        Location.getCurrentPositionAsync({
          accuracy: Location.Accuracy.High,
        }),
        new Promise((_, reject) =>
          setTimeout(() => reject(new Error('timeout')), 10000)
        ),
      ]) as Location.LocationObject;

      // Get coordinates (WGS84 format from Expo Location)
      const { latitude, longitude } = position.coords;

      // Convert WGS84 to GCJ-02 (Gaode coordinate system)
      const gcjCoords = wgs84ToGcj02(latitude, longitude);

      setLocation({
        latitude: gcjCoords.lat,
        longitude: gcjCoords.lng,
      });

      // Move visible map to current location if available
      if (visibleMapViewRef.current) {
        visibleMapViewRef.current.moveCamera({
          target: {
            latitude: gcjCoords.lat,
            longitude: gcjCoords.lng,
          },
          zoom: 16,
        }, 500);
      }

      setIsLocating(false);
    } catch (error: any) {
      console.error('Failed to get location:', error);
      setLocationError(`Failed to get location: ${error.message || 'unknown error'}`);
      setIsLocating(false);
    }
  }, []);

  // Validate form
  const validateForm = (): boolean => {
    let isValid = true;

    if (!title.trim()) {
      setTitleError('Title is required');
      isValid = false;
    } else {
      setTitleError('');
    }

    if (unlockType === 'time' && !unlockAt.trim()) {
      Alert.alert('Validation Error', 'Please set an unlock date for time-based capsules');
      isValid = false;
    }

    // Location is always set now (has default), so no need to check

    return isValid;
  };

  // Handle submit
  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    setLoading(true);

    try {
      // Parse tags
      const tagsArray = tags.trim() ? tags.split(',').map(t => t.trim()).filter(t => t) : undefined;

      // Create capsule
      const capsule = await createCapsule({
        title: title.trim(),
        content: content.trim() || null,
        latitude: location.latitude,
        longitude: location.longitude,
        unlock_type: unlockType,
        unlock_at: unlockType === 'time' ? unlockAt.trim() : null,
        geofence_radius: unlockType === 'location' ? parseInt(geofenceRadius, 10) : undefined,
        tags: tagsArray,
        visibility,
      });

      setSnackbarMessage('Capsule created successfully!');
      setSnackbarVisible(true);

      setTimeout(() => {
        router.back();
      }, 1500);
    } catch (error: any) {
      console.error('Failed to create capsule:', error);
      const errorMsg = error.response?.data?.detail || error.response?.data?.detail?.detail || 'Failed to create capsule';
      Alert.alert('Error', errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Hidden MapView to initialize AMap SDK - reused from map page pattern */}
      {hasValidKey && Platform.OS !== 'web' && MapView && (
        <View style={styles.hiddenMap}>
          <MapView
            ref={hiddenMapViewRef}
            style={styles.map}
            initialCameraPosition={{
              target: { latitude: 39.9042, longitude: 116.4074 }, // Beijing default
              zoom: 10,
            }}
          />
        </View>
      )}

      <ScrollView style={styles.container}>
        {/* Title */}
        <View style={styles.field}>
          <Text style={styles.label}>Title *</Text>
          <TextInput
            style={styles.input}
            value={title}
            onChangeText={setTitle}
            placeholder="Enter capsule title"
            placeholderTextColor="#999"
            maxLength={100}
          />
          <HelperText type="error" visible={!!titleError}>
            {titleError}
          </HelperText>
        </View>

        {/* Content */}
        <View style={styles.field}>
          <Text style={styles.label}>Content</Text>
          <TextInput
            style={[styles.input, styles.textArea]}
            value={content}
            onChangeText={setContent}
            placeholder="Write your message..."
            placeholderTextColor="#999"
            multiline
            numberOfLines={5}
            maxLength={5000}
          />
        </View>

        {/* Location */}
        <View style={styles.field}>
          <Text style={styles.label}>Location *</Text>
          <View style={styles.locationInfo}>
            <Text style={styles.locationText}>
              Lat: {location.latitude.toFixed(6)}, Lng: {location.longitude.toFixed(6)}
            </Text>
            <Button
              mode="text"
              onPress={getCurrentLocation}
              loading={isLocating}
              disabled={isLocating}
              compact
              icon="map-marker"
              style={styles.locationButton}
            >
              Current
            </Button>
          </View>
          <HelperText type="info" visible>
            Tap on the map or drag the pin to select location
          </HelperText>
          <HelperText type="error" visible={!!locationError}>
            {locationError}
          </HelperText>
        </View>

        {/* Map Selection (native only) - always visible */}
        {Platform.OS !== 'web' && MapView ? (
          <View style={styles.field}>
            <Text style={styles.label}>Select Location</Text>
            <View style={styles.mapContainer}>
              <MapView
                ref={visibleMapViewRef}
                style={styles.map}
                initialCameraPosition={{
                  target: {
                    latitude: defaultLocation.latitude,
                    longitude: defaultLocation.longitude,
                  },
                  zoom: 16,
                }}
                onPress={handleMapPress}
              >
                {Marker && location && (
                  <Marker
                    position={{
                      latitude: location.latitude,
                      longitude: location.longitude,
                    }}
                    draggable
                    onDragEnd={handleMarkerDragEnd}
                  >
                    <View style={styles.marker}>
                      <View style={styles.markerInner} />
                    </View>
                  </Marker>
                )}
              </MapView>
            </View>
          </View>
        ) : Platform.OS === 'web' ? (
          <View style={styles.field}>
            <Text style={styles.label}>Map Selection</Text>
            <View style={styles.webPlaceholder}>
              <Text style={styles.webPlaceholderText}>Map is not available on web</Text>
              <Text style={styles.webPlaceholderHint}>Please use the mobile app to select a location</Text>
            </View>
          </View>
        ) : (
          <View style={styles.field}>
            <Text style={styles.label}>Map Selection</Text>
            <View style={styles.webPlaceholder}>
              <Text style={styles.webPlaceholderText}>Map keys not configured</Text>
              <Text style={styles.webPlaceholderHint}>Add Gaode API keys to app.config.ts</Text>
            </View>
          </View>
        )}

        {/* Unlock Type */}
        <View style={styles.field}>
          <Text style={styles.label}>Unlock Type</Text>
          <View style={styles.unlockTypeButtons}>
            {(['none', 'time', 'location'] as UnlockType[]).map((type) => (
              <TouchableOpacity
                key={type}
                style={[
                  styles.unlockTypeButton,
                  unlockType === type && styles.unlockTypeButtonActive,
                ]}
                onPress={() => setUnlockType(type)}
              >
                <Text
                  style={[
                    styles.unlockTypeButtonText,
                    unlockType === type && styles.unlockTypeButtonTextActive,
                  ]}
                >
                  {type === 'none' ? 'Instant' : type === 'time' ? 'Time' : 'Location'}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Time-based unlock */}
        {unlockType === 'time' && (
          <View style={styles.field}>
            <Text style={styles.label}>Unlock Date</Text>
            <TextInput
              style={styles.input}
              value={unlockAt}
              onChangeText={setUnlockAt}
              placeholder="YYYY-MM-DD HH:MM:SS"
              placeholderTextColor="#999"
            />
            <HelperText type="info" visible>
              Format: YYYY-MM-DD HH:MM:SS (e.g., 2026-12-31 23:59:59)
            </HelperText>
          </View>
        )}

        {/* Location-based unlock */}
        {unlockType === 'location' && (
          <View style={styles.field}>
            <Text style={styles.label}>Geofence Radius (meters)</Text>
            <TextInput
              style={styles.input}
              value={geofenceRadius}
              onChangeText={setGeofenceRadius}
              placeholder="100"
              placeholderTextColor="#999"
              keyboardType="number-pad"
            />
          </View>
        )}

        {/* Visibility */}
        <View style={styles.field}>
          <Text style={styles.label}>Visibility</Text>
          <View style={styles.visibilityButtons}>
            {(['private', 'friends', 'public'] as CapsuleVisibility[]).map((v) => (
              <TouchableOpacity
                key={v}
                style={[
                  styles.visibilityButton,
                  visibility === v && styles.visibilityButtonActive,
                ]}
                onPress={() => setVisibility(v)}
              >
                <Text
                  style={[
                    styles.visibilityButtonText,
                    visibility === v && styles.visibilityButtonTextActive,
                  ]}
                >
                  {v.charAt(0).toUpperCase() + v.slice(1)}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Tags */}
        <View style={styles.field}>
          <Text style={styles.label}>Tags</Text>
          <TextInput
            style={styles.input}
            value={tags}
            onChangeText={setTags}
            placeholder="tag1, tag2, tag3"
            placeholderTextColor="#999"
          />
          <HelperText type="info" visible>
            Separate multiple tags with commas
          </HelperText>
        </View>

        {/* Submit Button */}
        <Button
          mode="contained"
          onPress={handleSubmit}
          loading={loading}
          disabled={loading}
          style={styles.submitButton}
        >
          Create Capsule
        </Button>

        {/* Snackbar */}
        <Snackbar
          visible={snackbarVisible}
          onDismiss={() => setSnackbarVisible(false)}
          duration={1500}
        >
          {snackbarMessage}
        </Snackbar>
      </ScrollView>
    </>
  );
}

const styles = StyleSheet.create({
  hiddenMap: {
    position: 'absolute',
    width: 1,
    height: 1,
    opacity: 0,
    zIndex: -1,
  },
  map: {
    flex: 1,
  },
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
    padding: 16,
  },
  field: {
    marginBottom: 20,
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#fff',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  textArea: {
    minHeight: 100,
    textAlignVertical: 'top',
  },
  locationInfo: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  locationText: {
    fontSize: 14,
    color: '#333',
  },
  locationButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  locationButtonText: {
    fontSize: 14,
    color: '#2f95dc',
  },
  getLocationButton: {
    marginTop: 8,
  },
  mapContainer: {
    height: 300,
    borderRadius: 8,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#ddd',
  },
  marker: {
    width: 24,
    height: 24,
    justifyContent: 'center',
    alignItems: 'center',
  },
  markerInner: {
    width: 20,
    height: 20,
    backgroundColor: '#2f95dc',
    borderRadius: 10,
    borderWidth: 3,
    borderColor: '#fff',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 3,
    elevation: 5,
  },
  webPlaceholder: {
    height: 200,
    borderRadius: 8,
    backgroundColor: '#f5f5f5',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#ddd',
    padding: 20,
  },
  webPlaceholderText: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
    marginBottom: 8,
  },
  webPlaceholderHint: {
    fontSize: 12,
    color: '#999',
    textAlign: 'center',
  },
  unlockTypeButtons: {
    flexDirection: 'row',
    gap: 8,
  },
  unlockTypeButton: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    alignItems: 'center',
  },
  unlockTypeButtonActive: {
    backgroundColor: '#2f95dc',
    borderColor: '#2f95dc',
  },
  unlockTypeButtonText: {
    fontSize: 14,
    color: '#666',
  },
  unlockTypeButtonTextActive: {
    color: '#fff',
    fontWeight: '600',
  },
  visibilityButtons: {
    flexDirection: 'row',
    gap: 8,
  },
  visibilityButton: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    alignItems: 'center',
  },
  visibilityButtonActive: {
    backgroundColor: '#2f95dc',
    borderColor: '#2f95dc',
  },
  visibilityButtonText: {
    fontSize: 14,
    color: '#666',
  },
  visibilityButtonTextActive: {
    color: '#fff',
    fontWeight: '600',
  },
  submitButton: {
    marginTop: 8,
    marginBottom: 20,
  },
});
