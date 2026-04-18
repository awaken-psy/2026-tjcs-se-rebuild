import { MaterialIcons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useRouter } from 'expo-router';
import React, { useCallback, useEffect, useLayoutEffect, useState } from 'react';
import {
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  useColorScheme,
  View,
} from 'react-native';
import { Button } from 'react-native-paper';
import { CapsuleStatus, CapsuleVisibility, listMyCapsules, SortBy, UnlockType } from '../../src/api/capsules';
import { TimelineView } from '../../src/components/TimelineView';
import { useAuth } from '../../src/hooks/useAuth';
import { Capsule } from '../../src/types';

type FilterOption = 'all' | CapsuleStatus | CapsuleVisibility | UnlockType;

export default function ProfileScreen() {
  const { user } = useAuth();
  const router = useRouter();
  const navigation = useNavigation();
  const colorScheme = useColorScheme();
  const isDarkMode = colorScheme === 'dark';

  const [capsules, setCapsules] = useState<Capsule[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sortBy, setSortBy] = useState<SortBy>('created_at');
  const [statusFilter, setStatusFilter] = useState<CapsuleStatus | 'all'>('all');
  const [visibilityFilter, setVisibilityFilter] = useState<CapsuleVisibility | 'all'>('all');
  const [unlockTypeFilter, setUnlockTypeFilter] = useState<UnlockType | 'all'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  // Set header right buttons
  useLayoutEffect(() => {
    navigation.setOptions({
      headerRight: () => (
        <View style={styles.headerButtons}>
          <TouchableOpacity style={styles.headerButton}>
            <MaterialIcons name="add" size={24} color={isDarkMode ? '#fff' : '#000'} />
          </TouchableOpacity>
          <TouchableOpacity style={styles.headerButton}>
            <MaterialIcons name="delete" size={24} color={isDarkMode ? '#fff' : '#000'} />
          </TouchableOpacity>
          <TouchableOpacity style={styles.headerButton}>
            <MaterialIcons name="analytics" size={24} color={isDarkMode ? '#fff' : '#000'} />
          </TouchableOpacity>
        </View>
      ),
    });
  }, [navigation, isDarkMode]);

  const fetchCapsules = useCallback(async () => {
    setIsLoading(true);
    try {
      const params: any = {
        sort_by: sortBy,
        page_size: 100,
      };

      // Only add filters if they are not 'all'
      if (statusFilter !== 'all') params.status = statusFilter;
      if (visibilityFilter !== 'all') params.visibility = visibilityFilter;
      if (unlockTypeFilter !== 'all') params.unlock_type = unlockTypeFilter;
      if (searchQuery.trim()) params.search = searchQuery.trim();

      const data = await listMyCapsules(params);
      setCapsules(data.items);
    } catch (error) {
      console.error('Failed to fetch capsules:', error);
    } finally {
      setIsLoading(false);
    }
  }, [sortBy, statusFilter, visibilityFilter, unlockTypeFilter, searchQuery]);

  // Fetch capsules when any filter changes
  useEffect(() => {
    fetchCapsules();
  }, [fetchCapsules]);

  return (
    <View style={styles.container}>
      {/* Filters Toggle Button */}
      <View style={styles.filterToggleContainer}>
        <TouchableOpacity
          style={styles.filterToggleButton}
          onPress={() => setShowFilters(!showFilters)}
        >
          <Text style={styles.filterToggleText}>
            {showFilters ? 'Hide Filters ▼' : 'Show Filters ▶'}
          </Text>
        </TouchableOpacity>
      </View>

      {/* Filters Panel */}
      {showFilters && (
        <View style={styles.filters}>
          {/* Search Box */}
          <View style={styles.searchContainer}>
            <TextInput
              style={styles.searchInput}
              placeholder="Search by title, content, or tags..."
              value={searchQuery}
              onChangeText={setSearchQuery}
              placeholderTextColor="#999"
            />
          </View>

          {/* Status Filter */}
          <View style={styles.filterSection}>
            <Text style={styles.filterLabel}>Status:</Text>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              style={styles.filterScroll}
              contentContainerStyle={styles.filterScrollContent}
            >
              {(['all', 'draft', 'pending', 'published', 'unlocked'] as (CapsuleStatus | 'all')[]).map((status) => (
                <TouchableOpacity
                  key={status}
                  style={[
                    styles.filterChip,
                    statusFilter === status && styles.filterChipActive,
                  ]}
                  onPress={() => setStatusFilter(status)}
                >
                  <Text
                    style={[
                      styles.filterChipText,
                      statusFilter === status && styles.filterChipTextActive,
                    ]}
                  >
                    {status === 'all' ? 'All' : status.charAt(0).toUpperCase() + status.slice(1)}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>

          {/* Visibility Filter */}
          <View style={styles.filterSection}>
            <Text style={styles.filterLabel}>Visibility:</Text>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              style={styles.filterScroll}
              contentContainerStyle={styles.filterScrollContent}
            >
              {(['all', 'private', 'friends', 'public'] as (CapsuleVisibility | 'all')[]).map((visibility) => (
                <TouchableOpacity
                  key={visibility}
                  style={[
                    styles.filterChip,
                    visibilityFilter === visibility && styles.filterChipActive,
                  ]}
                  onPress={() => setVisibilityFilter(visibility)}
                >
                  <Text
                    style={[
                      styles.filterChipText,
                      visibilityFilter === visibility && styles.filterChipTextActive,
                    ]}
                  >
                    {visibility === 'all' ? 'All' : visibility.charAt(0).toUpperCase() + visibility.slice(1)}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>

          {/* Unlock Type Filter */}
          <View style={styles.filterSection}>
            <Text style={styles.filterLabel}>Unlock Type:</Text>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              style={styles.filterScroll}
              contentContainerStyle={styles.filterScrollContent}
            >
              {(['all', 'time', 'location', 'none'] as (UnlockType | 'all')[]).map((type) => (
                <TouchableOpacity
                  key={type}
                  style={[
                    styles.filterChip,
                    unlockTypeFilter === type && styles.filterChipActive,
                  ]}
                  onPress={() => setUnlockTypeFilter(type)}
                >
                  <Text
                    style={[
                      styles.filterChipText,
                      unlockTypeFilter === type && styles.filterChipTextActive,
                    ]}
                  >
                    {type === 'all' ? 'All' : type.charAt(0).toUpperCase() + type.slice(1)}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>

          {/* Sort Toggle */}
          <View style={styles.sortContainer}>
            <Text style={styles.sortLabel}>Sort by:</Text>
            <View style={styles.sortButtons}>
              <TouchableOpacity
                style={[styles.sortButton, sortBy === 'created_at' && styles.sortButtonActive]}
                onPress={() => setSortBy('created_at')}
              >
                <Text
                  style={[styles.sortButtonText, sortBy === 'created_at' && styles.sortButtonTextActive]}
                >
                  Created
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.sortButton, sortBy === 'unlock_at' && styles.sortButtonActive]}
                onPress={() => setSortBy('unlock_at')}
              >
                <Text
                  style={[styles.sortButtonText, sortBy === 'unlock_at' && styles.sortButtonTextActive]}
                >
                  Unlock
                </Text>
              </TouchableOpacity>
            </View>
          </View>

          {/* Clear Filters Button */}
          {(statusFilter !== 'all' || visibilityFilter !== 'all' || unlockTypeFilter !== 'all' || searchQuery.trim()) && (
            <TouchableOpacity
              style={styles.clearButton}
              onPress={() => {
                setStatusFilter('all');
                setVisibilityFilter('all');
                setUnlockTypeFilter('all');
                setSearchQuery('');
              }}
            >
              <Text style={styles.clearButtonText}>Clear All Filters</Text>
            </TouchableOpacity>
          )}
        </View>
      )}

      {/* Capsules List */}
      {isLoading ? (
        <ActivityIndicator size="large" style={styles.loading} />
      ) : capsules.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>
            {searchQuery || statusFilter !== 'all' || visibilityFilter !== 'all' || unlockTypeFilter !== 'all'
              ? 'No capsules match your filters'
              : 'No capsules yet. Create your first capsule!'}
          </Text>
        </View>
      ) : (
        <TimelineView
          capsules={capsules}
          sortBy={sortBy}
          onCapsulePress={(capsule) => {
            console.log('Capsule pressed:', capsule.id);
            // Navigate to capsule detail (Phase 7 scope)
          }}
        />
      )}

      {/* Admin Button */}
      {user?.role === 'admin' && (
        <View style={styles.adminContainer}>
          <Button
            mode="contained"
            icon="shield"
            onPress={() => router.push('/(admin)/index')}
            style={styles.adminButton}
          >
            管理入口
          </Button>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  filterToggleContainer: {
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  filterToggleButton: {
    padding: 12,
    alignItems: 'center',
  },
  filterToggleText: {
    fontSize: 14,
    color: '#2f95dc',
    fontWeight: '600',
  },
  filters: {
    backgroundColor: '#fff',
    padding: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  filterSection: {
    marginBottom: 12,
  },
  filterLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  filterScroll: { marginBottom: 4 },
  filterScrollContent: { gap: 8 },
  filterChip: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: '#f0f0f0',
    borderWidth: 1,
    borderColor: '#ddd',
  },
  filterChipActive: {
    backgroundColor: '#2f95dc',
    borderColor: '#2f95dc',
  },
  filterChipText: { fontSize: 14, color: '#666' },
  filterChipTextActive: { color: '#fff', fontWeight: '600' },
  searchContainer: { marginBottom: 12 },
  searchInput: {
    backgroundColor: '#f0f0f0',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  sortContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  sortLabel: { fontSize: 14, color: '#666' },
  sortButtons: { flexDirection: 'row', gap: 8 },
  sortButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: '#f0f0f0',
    borderWidth: 1,
    borderColor: '#ddd',
  },
  sortButtonActive: {
    backgroundColor: '#2f95dc',
    borderColor: '#2f95dc',
  },
  sortButtonText: { fontSize: 14, color: '#666' },
  sortButtonTextActive: { color: '#fff', fontWeight: '600' },
  clearButton: {
    padding: 12,
    borderRadius: 8,
    backgroundColor: '#ff5252',
    alignItems: 'center',
    marginTop: 8,
  },
  clearButtonText: {
    color: '#fff',
    fontWeight: '600',
  },
  loading: { flex: 1, justifyContent: 'center' },
  empty: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  emptyText: {
    color: '#999',
    fontSize: 16,
    textAlign: 'center',
  },
  adminContainer: {
    position: 'absolute',
    bottom: 20,
    left: 16,
    right: 16,
  },
  adminButton: {
    backgroundColor: '#ff9800',
  },
  headerButtons: {
    flexDirection: 'row',
    gap: 14,
  },
  headerButton: {
    padding: 4,
  },
});
