import * as Location from 'expo-location';
import { useLocalSearchParams, useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Image,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { Button, Chip, HelperText, Snackbar } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { CapsuleVisibility, UnlockType, createCapsule, updateCapsule, getCapsule } from '../src/api/capsules';
import { listMedia, presignUpload, confirmUpload, deleteMedia, MediaItem } from '../src/api/media';
import { MediaPicker } from '../src/components/MediaPicker';
import { Capsule } from '../src/types';
import { wgs84ToGcj02 } from '../src/utils/coords';

interface LocationCoords {
  latitude: number;
  longitude: number;
}

export default function CreateCapsuleScreen() {
  const router = useRouter();
  const searchParams = useLocalSearchParams();
  const capsuleId = searchParams.capsuleId ? Number(searchParams.capsuleId) : null;
  const isEditMode = !!capsuleId;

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
  const [isLoadingCapsule, setIsLoadingCapsule] = useState(false);

  // Form state
  const [titleError, setTitleError] = useState('');
  const [unlockType, setUnlockType] = useState<UnlockType>('none');
  const [visibility, setVisibility] = useState<CapsuleVisibility>('private');
  const [unlockAt, setUnlockAt] = useState('');
  const [geofenceRadius, setGeofenceRadius] = useState('100');

  // Tags state
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState('');

  // Media state
  const [media, setMedia] = useState<MediaItem[]>([]);
  const [savedCapsuleId, setSavedCapsuleId] = useState<number | null>(null);
  const effectiveCapsuleId = capsuleId || savedCapsuleId;

  // Pending images for create mode (local URIs, uploaded after capsule creation)
  const [pendingImages, setPendingImages] = useState<{ uri: string; type: string }[]>([]);

  const addPendingImage = useCallback(async () => {
    if (media.length + pendingImages.length >= 9) {
      Alert.alert('提示', '最多上传 9 张图片');
      return;
    }
    let ImagePicker: any;
    try { ImagePicker = require('expo-image-picker'); } catch { return; }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.8,
      allowsMultipleSelection: false,
    });
    if (result.canceled || !result.assets?.[0]) return;
    const asset = result.assets[0];
    setPendingImages(prev => [...prev, {
      uri: asset.uri,
      type: asset.type === 'image/png' ? 'image/png' : 'image/jpeg',
    }]);
  }, [media.length, pendingImages.length]);

  const removePendingImage = useCallback((index: number) => {
    setPendingImages(prev => prev.filter((_, i) => i !== index));
  }, []);

  // Load capsule data in edit mode
  useEffect(() => {
    if (isEditMode && capsuleId) {
      loadCapsuleData();
    }
  }, [isEditMode, capsuleId]);

  const loadCapsuleData = useCallback(async () => {
    if (!capsuleId) return;

    setIsLoadingCapsule(true);
    try {
      const capsule = await getCapsule(capsuleId);

      setTitle(capsule.title);
      setContent(capsule.content || '');
      setLocation({ latitude: capsule.latitude, longitude: capsule.longitude });
      setUnlockType(capsule.unlock_type);
      setVisibility(capsule.visibility);
      setUnlockAt(capsule.unlock_at || '');
      setTags(capsule.tags || []);

      // Load existing media
      try {
        const mediaRes = await listMedia(capsuleId);
        setMedia(mediaRes.items);
      } catch {}
    } catch (error) {
      console.error('Failed to load capsule:', error);
      Alert.alert('错误', '无法加载胶囊数据');
    } finally {
      setIsLoadingCapsule(false);
    }
  }, [capsuleId]);

  // Add tag
  const addTag = useCallback(() => {
    const trimmedTag = tagInput.trim();
    if (trimmedTag && !tags.includes(trimmedTag)) {
      setTags([...tags, trimmedTag]);
      setTagInput('');
    }
  }, [tagInput, tags]);

  // Remove tag
  const removeTag = useCallback((tagToRemove: string) => {
    setTags(tags.filter(tag => tag !== tagToRemove));
  }, [tags]);

  // Get current location using Expo Location API
  const getCurrentLocation = useCallback(async () => {
    if (Platform.OS === 'web') {
      setLocationError('Location not available on web');
      return;
    }

    setIsLocating(true);
    setLocationError('');

    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        setLocationError('Location permission not granted');
        setIsLocating(false);
        return;
      }

      const position = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.High,
      });

      // Get coordinates (WGS84 format from Expo Location)
      const { latitude, longitude } = position.coords;

      // Convert WGS84 to GCJ-02 (Gaode coordinate system)
      const gcjCoords = wgs84ToGcj02(latitude, longitude);

      setLocation({
        latitude: gcjCoords.lat,
        longitude: gcjCoords.lng,
      });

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

    return isValid;
  };

  // Handle submit
  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    setLoading(true);

    try {
      if (isEditMode && capsuleId) {
        // Update existing capsule
        await updateCapsule(capsuleId, {
          title: title.trim(),
          content: content.trim() || null,
          latitude: location.latitude,
          longitude: location.longitude,
          unlock_type: unlockType,
          unlock_at: unlockType === 'time' ? unlockAt.trim() : null,
          geofence_radius: unlockType === 'location' ? parseInt(geofenceRadius, 10) : undefined,
          tags: tags.length > 0 ? tags : undefined,
          visibility,
        });
        setSnackbarMessage('胶囊更新成功！');
      } else {
        // Create new capsule
        const created = await createCapsule({
          title: title.trim(),
          content: content.trim() || null,
          latitude: location.latitude,
          longitude: location.longitude,
          unlock_type: unlockType,
          unlock_at: unlockType === 'time' ? unlockAt.trim() : null,
          geofence_radius: unlockType === 'location' ? parseInt(geofenceRadius, 10) : undefined,
          tags: tags.length > 0 ? tags : undefined,
          visibility,
        });

        // Upload pending images
        for (const img of pendingImages) {
          try {
            const filename = img.uri.split('/').pop() || 'photo.jpg';
            const presign = await presignUpload(created.id, filename, img.type);
            const fileResponse = await fetch(img.uri);
            const blob = await fileResponse.blob();
            const uploadRes = await fetch(presign.upload_url, {
              method: 'PUT',
              body: blob,
              headers: { 'Content-Type': img.type },
            });
            if (!uploadRes.ok) throw new Error('Upload failed');
            await confirmUpload(created.id, presign.object_key);
          } catch (uploadErr) {
            console.error('Failed to upload image:', uploadErr);
          }
        }

        setSnackbarMessage('胶囊创建成功！');
      }

      setSnackbarVisible(true);
      setTimeout(() => {
        router.back();
      }, 1500);
    } catch (error: any) {
      console.error('Failed to save capsule:', error);
      const errorMsg = error.response?.data?.detail || error.response?.data?.detail?.detail || '保存胶囊失败';
      Alert.alert('错误', errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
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

      {/* Media */}
      <View style={styles.field}>
        <Text style={styles.label}>图片</Text>
        {effectiveCapsuleId ? (
          <MediaPicker
            capsuleId={effectiveCapsuleId}
            media={media}
            onMediaUpdate={setMedia}
          />
        ) : (
          <View style={styles.imageRow}>
            {pendingImages.map((img, index) => (
              <View key={index} style={styles.imageContainer}>
                <Image source={{ uri: img.uri }} style={styles.imageThumb} />
                <TouchableOpacity style={styles.deleteBtn} onPress={() => removePendingImage(index)}>
                  <MaterialIcons name="close" size={16} color="#fff" />
                </TouchableOpacity>
              </View>
            ))}
            {pendingImages.length < 9 && (
              <Button
                mode="outlined"
                icon="image-plus"
                onPress={addPendingImage}
                style={styles.addBtn}
              >
                添加图片
              </Button>
            )}
          </View>
        )}
      </View>

      {/* Location */}
      <View style={styles.field}>
        <Text style={styles.label}>Location *</Text>
        <View style={styles.locationInfo}>
          <Text style={styles.locationText}>
            Lat: {location.latitude.toFixed(6)}, Lng: {location.longitude.toFixed(6)}
          </Text>
        </View>
        <Button
          mode="contained"
          onPress={getCurrentLocation}
          loading={isLocating}
          disabled={isLocating}
          icon="crosshairs-gps"
          style={styles.locationButton}
        >
          Get Current Location
        </Button>
        <HelperText type="info" visible>
          Default: Tongji University. Tap button to use your GPS location.
        </HelperText>
        <HelperText type="error" visible={!!locationError}>
          {locationError}
        </HelperText>
      </View>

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
                {type === 'none' ? 'None' : type === 'time' ? 'Time' : 'Location'}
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
        <View style={styles.tagInputContainer}>
          <TextInput
            style={styles.tagInput}
            value={tagInput}
            onChangeText={setTagInput}
            placeholder="Add a tag..."
            placeholderTextColor="#999"
            maxLength={20}
            onSubmitEditing={addTag}
          />
          <Button
            mode="contained"
            onPress={addTag}
            disabled={!tagInput.trim()}
            style={styles.addTagButton}
            compact
          >
            Add
          </Button>
        </View>
        {tags.length > 0 && (
          <View style={styles.tagsContainer}>
            {tags.map((tag, index) => (
              <Chip
                key={index}
                onClose={() => removeTag(tag)}
                style={styles.tagChip}
                textStyle={styles.tagChipText}
              >
                {tag}
              </Chip>
            ))}
          </View>
        )}
        <HelperText type="info" visible>
          Add tags to categorize your capsule
        </HelperText>
      </View>

      {/* Submit Button */}
      <Button
        mode="contained"
        onPress={handleSubmit}
        loading={loading || isLoadingCapsule}
        disabled={loading || isLoadingCapsule}
        style={styles.submitButton}
      >
        {isEditMode ? '更新胶囊' : '创建胶囊'}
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
  );
}

const styles = StyleSheet.create({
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
    backgroundColor: '#fff',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderWidth: 1,
    borderColor: '#ddd',
    marginBottom: 8,
  },
  locationText: {
    fontSize: 14,
    color: '#333',
    textAlign: 'center',
  },
  locationButton: {
    marginTop: 4,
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
  tagInputContainer: {
    flexDirection: 'row',
    gap: 8,
  },
  tagInput: {
    flex: 1,
    backgroundColor: '#fff',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  addTagButton: {
    borderRadius: 8,
  },
  tagsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginTop: 12,
  },
  tagChip: {
    backgroundColor: '#e3f2fd',
  },
  tagChipText: {
    color: '#1976d2',
  },
  submitButton: {
    marginTop: 8,
    marginBottom: 20,
  },
  imageRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  imageContainer: {
    position: 'relative',
  },
  imageThumb: {
    width: 80,
    height: 80,
    borderRadius: 8,
  },
  deleteBtn: {
    position: 'absolute',
    top: -6,
    right: -6,
    backgroundColor: 'rgba(0,0,0,0.6)',
    borderRadius: 10,
    width: 20,
    height: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  addBtn: {
    borderColor: '#ddd',
    borderStyle: 'dashed',
  },
});
