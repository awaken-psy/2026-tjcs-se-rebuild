import React, { useEffect, useState } from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Chip, SegmentedButtons, Text } from 'react-native-paper';
import { useMapStore } from '../stores/mapStore';
import { getPopularTags } from '../api/map';

export function FilterBar() {
  const { filters, setFilters } = useMapStore();
  const [tags, setTags] = useState<string[]>([]);

  useEffect(() => {
    getPopularTags().then(setTags).catch(() => {});
  }, []);

  const toggleTag = (tag: string) => {
    const currentTags = filters.tags;
    if (currentTags.includes(tag)) {
      setFilters({ tags: currentTags.filter(t => t !== tag) });
    } else {
      setFilters({ tags: [...currentTags, tag] });
    }
  };

  return (
    <View style={styles.container}>
      {tags.length > 0 && (
        <>
          <Text variant="labelMedium" style={styles.label}>Tags</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.tagsScroll}>
            {tags.map(tag => (
              <Chip
                key={tag}
                selected={filters.tags.includes(tag)}
                onPress={() => toggleTag(tag)}
                style={styles.chip}
                mode="outlined"
              >
                {tag}
              </Chip>
            ))}
          </ScrollView>
        </>
      )}

      <SegmentedButtons
        value={filters.status || 'all'}
        onValueChange={(value) => setFilters({ status: value === 'all' ? null : value as 'published' | 'unlocked' })}
        buttons={[
          { value: 'all', label: 'All' },
          { value: 'published', label: 'Locked' },
          { value: 'unlocked', label: 'Opened' },
        ]}
        style={styles.statusButtons}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 8,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  label: { marginBottom: 4 },
  tagsScroll: { marginBottom: 8 },
  chip: { marginRight: 8 },
  statusButtons: { marginTop: 4 },
});
