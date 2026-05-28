import React, { useState, useCallback, useEffect } from 'react';
import { View, Image, StyleSheet, TouchableOpacity, ActivityIndicator, Alert } from 'react-native';
import { Button } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { presignUpload, confirmUpload, deleteMedia, getMediaUrl, MediaItem } from '../api/media';

const MAX_IMAGES = 9;

interface MediaPickerProps {
  capsuleId: number;
  media: MediaItem[];
  onMediaUpdate: (media: MediaItem[]) => void;
}

export function MediaPicker({ capsuleId, media, onMediaUpdate }: MediaPickerProps) {
  const [uploading, setUploading] = useState(false);
  const [urlMap, setUrlMap] = useState<Record<number, string>>({});

  // Resolve presigned URLs for thumbnails
  useEffect(() => {
    let cancelled = false;
    const missing = media.filter(m => !urlMap[m.id]);
    if (missing.length === 0) return;

    Promise.all(
      missing.map(m => getMediaUrl(m.id).then(r => ({ id: m.id, url: r.url })).catch(() => null))
    ).then(results => {
      if (cancelled) return;
      const newUrls: Record<number, string> = {};
      for (const r of results) {
        if (r) newUrls[r.id] = r.url;
      }
      setUrlMap(prev => ({ ...prev, ...newUrls }));
    });

    return () => { cancelled = true; };
  }, [media]);

  const pickImage = useCallback(async () => {
    console.log('[MediaPicker] pickImage called');
    if (media.length >= MAX_IMAGES) {
      Alert.alert('提示', `最多上传 ${MAX_IMAGES} 张图片`);
      return;
    }

    let ImagePicker: any;
    try {
      ImagePicker = require('expo-image-picker');
    } catch {
      Alert.alert('功能不可用', '图片选择功能需要更新应用版本');
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.8,
      allowsMultipleSelection: false,
    });

    if (result.canceled || !result.assets?.[0]) return;

    const asset = result.assets[0];
    const filename = asset.uri.split('/').pop() || 'photo.jpg';
    const contentType = asset.type === 'image/png' ? 'image/png' : 'image/jpeg';

    setUploading(true);
    try {
      const presign = await presignUpload(capsuleId, filename, contentType);

      // Upload to MinIO: fetch the local file as blob then PUT
      const fileResponse = await fetch(asset.uri);
      const blob = await fileResponse.blob();
      const uploadRes = await fetch(presign.upload_url, {
        method: 'PUT',
        body: blob,
        headers: { 'Content-Type': contentType },
      });
      if (!uploadRes.ok) throw new Error('Upload failed');

      const confirmed = await confirmUpload(capsuleId, presign.object_key);
      onMediaUpdate([...media, confirmed]);
    } catch (error: any) {
      Alert.alert('上传失败', error?.message || '请重试');
    } finally {
      setUploading(false);
    }
  }, [capsuleId, media, onMediaUpdate]);

  const handleDelete = useCallback(async (item: MediaItem) => {
    try {
      await deleteMedia(item.id);
      onMediaUpdate(media.filter(m => m.id !== item.id));
      setUrlMap(prev => {
        const next = { ...prev };
        delete next[item.id];
        return next;
      });
    } catch {
      Alert.alert('删除失败', '请重试');
    }
  }, [media, onMediaUpdate]);

  const showAdd = !uploading && media.length < MAX_IMAGES;

  return (
    <View style={styles.container}>
      <View style={styles.row}>
        {media.map(item => {
          const uri = urlMap[item.id];
          return (
            <View key={item.id} style={styles.imageContainer}>
              {uri ? (
                <Image source={{ uri }} style={styles.image} />
              ) : (
                <View style={[styles.image, { backgroundColor: '#eee' }]} />
              )}
              <TouchableOpacity style={styles.deleteBtn} onPress={() => handleDelete(item)}>
                <MaterialIcons name="close" size={16} color="#fff" />
              </TouchableOpacity>
            </View>
          );
        })}
        {showAdd && (
          <Button
            mode="outlined"
            icon="image-plus"
            onPress={pickImage}
            style={styles.addBtn}
          >
            添加图片
          </Button>
        )}
      </View>
      {uploading && <ActivityIndicator size="small" style={styles.loader} />}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { marginVertical: 8 },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  addBtn: {
    borderColor: '#ddd',
    borderStyle: 'dashed',
  },
  imageContainer: { position: 'relative', marginRight: 8 },
  image: {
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
  loader: { marginTop: 4 },
});
