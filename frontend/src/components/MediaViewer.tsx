import React, { useState, useEffect } from 'react';
import { View, Image, FlatList, StyleSheet, ActivityIndicator, TouchableOpacity, Text } from 'react-native';
import ImageView from 'react-native-image-viewing';
import { listMedia, getMediaUrl, MediaItem } from '../api/media';

interface MediaViewerProps {
  capsuleId: number;
  editable?: boolean;
  onMediaChange?: () => void;
}

export function MediaViewer({ capsuleId }: MediaViewerProps) {
  const [media, setMedia] = useState<MediaItem[]>([]);
  const [urls, setUrls] = useState<string[]>([]);
  const [viewerIndex, setViewerIndex] = useState(0);
  const [viewerVisible, setViewerVisible] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadMedia();
  }, [capsuleId]);

  const loadMedia = async () => {
    try {
      setLoading(true);
      const res = await listMedia(capsuleId);
      setMedia(res.items);
      // Resolve presigned URLs for thumbnails
      const urlPromises = res.items.map(m => getMediaUrl(m.id).then(r => r.url).catch(() => ''));
      const resolved = await Promise.all(urlPromises);
      setUrls(resolved.filter(Boolean));
    } catch {
      // No media or access denied
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <ActivityIndicator size="small" style={styles.loader} />;
  }

  if (urls.length === 0) {
    return null;
  }

  return (
    <View style={styles.container}>
      <FlatList
        horizontal
        nestedScrollEnabled
        data={urls}
        keyExtractor={(_, i) => String(i)}
        renderItem={({ item, index }) => (
          <TouchableOpacity onPress={() => { setViewerIndex(index); setViewerVisible(true); }}>
            <Image source={{ uri: item }} style={styles.thumb} />
          </TouchableOpacity>
        )}
        showsHorizontalScrollIndicator={false}
      />
      <ImageView
        images={urls.map(uri => ({ uri }))}
        imageIndex={viewerIndex}
        visible={viewerVisible}
        onRequestClose={() => setViewerVisible(false)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { marginVertical: 8 },
  loader: { marginVertical: 8 },
  thumb: {
    width: 100,
    height: 100,
    borderRadius: 8,
    marginRight: 8,
    backgroundColor: '#eee',
  },
});
