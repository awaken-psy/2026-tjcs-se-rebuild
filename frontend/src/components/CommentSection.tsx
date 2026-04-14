import React, { useState, useEffect } from 'react';
import { View, Text, FlatList, TextInput, TouchableOpacity, StyleSheet } from 'react-native';
import { getComments, createComment, Comment as CommentType } from '../api/comments';

interface CommentSectionProps {
  capsuleId: number;
}

export function CommentSection({ capsuleId }: CommentSectionProps) {
  const [comments, setComments] = useState<CommentType[]>([]);
  const [sortBy, setSortBy] = useState<'latest' | 'top'>('latest');
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(false);
  const [posting, setPosting] = useState(false);

  useEffect(() => {
    loadComments();
  }, [capsuleId, sortBy]);

  const loadComments = async () => {
    setLoading(true);
    try {
      const result = await getComments(capsuleId, sortBy);
      setComments(result.items);
    } catch (error) {
      console.error('Failed to load comments:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!newComment.trim() || posting) return;
    setPosting(true);
    try {
      await createComment(capsuleId, newComment.trim());
      setNewComment('');
      loadComments();
    } catch (error) {
      console.error('Failed to post comment:', error);
    } finally {
      setPosting(false);
    }
  };

  const formatTimeAgo = (dateStr: string): string => {
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    return `${days}d ago`;
  };

  const renderComment = (comment: CommentType, depth: number = 0): React.ReactElement => (
    <View key={comment.id} style={[styles.commentItem, depth > 0 && styles.replyItem]}>
      <View style={styles.commentHeader}>
        <Text style={styles.userName}>{comment.user_display_name || 'Anonymous'}</Text>
        <Text style={styles.time}>{formatTimeAgo(comment.created_at)}</Text>
      </View>
      <Text style={styles.content}>{comment.content}</Text>
      {comment.replies && comment.replies.length > 0 && (
        <View style={styles.replies}>
          {comment.replies.map((reply) => renderComment(reply, depth + 1))}
        </View>
      )}
    </View>
  );

  return (
    <View style={styles.container}>
      {/* Comment input */}
      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder="Add a comment..."
          value={newComment}
          onChangeText={setNewComment}
          maxLength={500}
          multiline
        />
        <TouchableOpacity style={styles.submitBtn} onPress={handleSubmit} disabled={posting}>
          <Text style={styles.submitText}>Post</Text>
        </TouchableOpacity>
      </View>

      {/* Sort toggle */}
      <View style={styles.sortRow}>
        <TouchableOpacity onPress={() => setSortBy('latest')}>
          <Text style={[styles.sortBtn, sortBy === 'latest' && styles.sortActive]}>Latest</Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={() => setSortBy('top')}>
          <Text style={[styles.sortBtn, sortBy === 'top' && styles.sortActive]}>Top</Text>
        </TouchableOpacity>
      </View>

      {/* Comment list */}
      {loading ? (
        <Text style={styles.loadingText}>Loading comments...</Text>
      ) : comments.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyTitle}>No comments yet</Text>
          <Text style={styles.emptyBody}>Be the first to comment</Text>
        </View>
      ) : (
        <FlatList
          data={comments}
          renderItem={({ item }) => renderComment(item)}
          keyExtractor={(item) => item.id.toString()}
          scrollEnabled={false}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { padding: 16 },
  inputRow: { flexDirection: 'row', gap: 8, marginBottom: 16 },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#E0E0E0',
    borderRadius: 8,
    padding: 12,
    minHeight: 44,
    fontSize: 14,
  },
  submitBtn: {
    backgroundColor: '#2f95dc',
    paddingHorizontal: 16,
    borderRadius: 8,
    justifyContent: 'center',
  },
  submitText: { color: '#fff', fontWeight: '600' },
  sortRow: { flexDirection: 'row', gap: 16, marginBottom: 16 },
  sortBtn: { fontSize: 14, color: '#666' },
  sortActive: { color: '#2f95dc', fontWeight: '600' },
  commentItem: { marginBottom: 16 },
  replyItem: { marginLeft: 24 },
  commentHeader: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 4 },
  userName: { fontWeight: '600', fontSize: 14 },
  time: { color: '#999', fontSize: 12 },
  content: { fontSize: 14, lineHeight: 20 },
  replies: {
    marginTop: 8,
    paddingLeft: 12,
    borderLeftWidth: 2,
    borderLeftColor: '#E0E0E0',
  },
  loadingText: { textAlign: 'center', color: '#999', paddingVertical: 16 },
  emptyState: { alignItems: 'center', paddingVertical: 32 },
  emptyTitle: { fontSize: 16, fontWeight: '600', color: '#666', marginBottom: 4 },
  emptyBody: { fontSize: 14, color: '#999' },
});
