import React, { useState } from 'react';
import { View, TouchableOpacity, Text, StyleSheet } from 'react-native';
import { MaterialIcons } from '@expo/vector-icons';
import { toggleLike, LikeToggleResponse } from '../api/likes';
import { Capsule } from '../types';

interface SocialActionsProps {
  capsule: Capsule;
  isLiked: boolean;
  likesCount: number;
  isBookmarked: boolean;
  onCommentPress: () => void;
  onReportPress: () => void;
  onBookmarkToggle: () => void;
  onLikeChange: (liked: boolean, count: number) => void;
}

export function SocialActions({
  capsule,
  isLiked,
  likesCount,
  isBookmarked,
  onCommentPress,
  onReportPress,
  onBookmarkToggle,
  onLikeChange,
}: SocialActionsProps) {
  const [liked, setLiked] = useState(isLiked);
  const [count, setCount] = useState(likesCount);
  const [loading, setLoading] = useState(false);

  const handleLikePress = async () => {
    if (loading) return;
    setLoading(true);
    try {
      const result = await toggleLike(capsule.id);
      setLiked(result.liked);
      setCount(result.likes_count);
      onLikeChange(result.liked, result.likes_count);
    } catch (error) {
      console.error('Failed to toggle like:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      {/* Like button */}
      <TouchableOpacity style={styles.button} onPress={handleLikePress} disabled={loading}>
        <MaterialIcons
          name={liked ? 'favorite' : 'favorite-border'}
          size={24}
          color={liked ? '#E53935' : '#666'}
        />
        <Text style={styles.count}>{count}</Text>
      </TouchableOpacity>

      {/* Bookmark button */}
      <TouchableOpacity style={styles.button} onPress={onBookmarkToggle}>
        <MaterialIcons
          name={isBookmarked ? 'bookmark' : 'bookmark-border'}
          size={24}
          color={isBookmarked ? '#2f95dc' : '#666'}
        />
      </TouchableOpacity>

      {/* Comment button */}
      <TouchableOpacity style={styles.button} onPress={onCommentPress}>
        <MaterialIcons name="chat-bubble-outline" size={24} color="#666" />
      </TouchableOpacity>

      {/* Report button */}
      <TouchableOpacity style={styles.button} onPress={onReportPress}>
        <MaterialIcons name="flag-outline" size={24} color="#666" />
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    paddingHorizontal: 24,
    paddingVertical: 16,
    gap: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  count: {
    fontSize: 14,
    color: '#666',
  },
});
