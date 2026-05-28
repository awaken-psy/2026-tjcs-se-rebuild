import React, { useState, useEffect } from 'react';
import { View, Text, FlatList, TextInput, TouchableOpacity, StyleSheet } from 'react-native';
import { getComments, createComment, Comment as CommentType } from '../api/comments';
import { MaterialIcons } from '@expo/vector-icons';

interface CommentSectionProps {
  capsuleId: number;
}

export function CommentSection({ capsuleId }: CommentSectionProps) {
  const [comments, setComments] = useState<CommentType[]>([]);
  const [sortBy, setSortBy] = useState<'latest' | 'top'>('latest');
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(false);
  const [posting, setPosting] = useState(false);
  const [replyTo, setReplyTo] = useState<CommentType | null>(null);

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
      await createComment(capsuleId, newComment.trim(), replyTo?.id);
      setNewComment('');
      setReplyTo(null);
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
    if (minutes < 60) return `${minutes}分钟前`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}小时前`;
    const days = Math.floor(hours / 24);
    return `${days}天前`;
  };

  const handleReply = (comment: CommentType) => {
    setReplyTo(comment);
  };

  const renderComment = (comment: CommentType, depth: number = 0): React.ReactElement => (
    <View key={comment.id} style={[styles.commentItem, depth > 0 && styles.replyItem]}>
      <View style={styles.commentHeader}>
        <Text style={styles.userName}>{comment.user_display_name || '匿名用户'}</Text>
        <Text style={styles.time}>{formatTimeAgo(comment.created_at)}</Text>
      </View>
      <Text style={styles.content}>{comment.content}</Text>
      <TouchableOpacity
        style={styles.replyBtn}
        onPress={() => handleReply(comment)}
      >
        <MaterialIcons name="reply" size={14} color="#666" />
        <Text style={styles.replyBtnText}>回复</Text>
      </TouchableOpacity>
      {comment.replies && comment.replies.length > 0 && (
        <View style={styles.replies}>
          {comment.replies.map((reply) => renderComment(reply, depth + 1))}
        </View>
      )}
    </View>
  );

  return (
    <View style={styles.container}>
      {/* Reply indicator */}
      {replyTo && (
        <View style={styles.replyIndicator}>
          <Text style={styles.replyIndicatorText}>
            回复 @{replyTo.user_display_name || '匿名用户'}
          </Text>
          <TouchableOpacity onPress={() => setReplyTo(null)}>
            <MaterialIcons name="close" size={18} color="#999" />
          </TouchableOpacity>
        </View>
      )}

      {/* Comment input */}
      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder={replyTo ? `回复 @${replyTo.user_display_name || '匿名用户'}...` : '写评论...'}
          value={newComment}
          onChangeText={setNewComment}
          maxLength={500}
          multiline
        />
        <TouchableOpacity style={styles.submitBtn} onPress={handleSubmit} disabled={posting}>
          <Text style={styles.submitText}>发送</Text>
        </TouchableOpacity>
      </View>

      {/* Sort toggle */}
      <View style={styles.sortRow}>
        <TouchableOpacity onPress={() => setSortBy('latest')}>
          <Text style={[styles.sortBtn, sortBy === 'latest' && styles.sortActive]}>最新</Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={() => setSortBy('top')}>
          <Text style={[styles.sortBtn, sortBy === 'top' && styles.sortActive]}>热门</Text>
        </TouchableOpacity>
      </View>

      {/* Comment list */}
      {loading ? (
        <Text style={styles.loadingText}>加载评论中...</Text>
      ) : comments.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyTitle}>暂无评论</Text>
          <Text style={styles.emptyBody}>快来发表第一条评论吧</Text>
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
  replyIndicator: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#E3F2FD',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    marginBottom: 8,
  },
  replyIndicatorText: {
    fontSize: 13,
    color: '#1565C0',
    fontWeight: '500',
  },
  inputRow: { flexDirection: 'row', gap: 8, marginBottom: 16 },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#E0E0E0',
    borderRadius: 8,
    padding: 12,
    minHeight: 44,
    fontSize: 14,
    backgroundColor: '#fff',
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
  replyBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginTop: 4,
    paddingVertical: 2,
  },
  replyBtnText: { fontSize: 12, color: '#666' },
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
