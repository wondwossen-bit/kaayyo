import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter, useLocalSearchParams } from 'expo-router';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Entry {
  title: string;
  text: string;
  type: string;
  notes?: string;
}

interface Section {
  title: string;
  entries: Entry[];
}

interface WorkDetail {
  id: string;
  name: string;
  language: string;
  sections: Section[];
  created_at: string;
}

export default function WorkDetailScreen() {
  const { id } = useLocalSearchParams();
  const [work, setWork] = useState<WorkDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedSections, setExpandedSections] = useState<Set<number>>(new Set([0]));
  const [expandedEntries, setExpandedEntries] = useState<Set<string>>(new Set());
  const router = useRouter();

  useEffect(() => {
    fetchWork();
  }, [id]);

  const fetchWork = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/works/${id}`);
      if (!response.ok) {
        throw new Error('Failed to fetch work');
      }
      const data = await response.json();
      setWork(data);
    } catch (error) {
      console.error('Error fetching work:', error);
      Alert.alert('Error', 'Failed to load work details');
    } finally {
      setLoading(false);
    }
  };

  const toggleSection = (index: number) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(index)) {
      newExpanded.delete(index);
    } else {
      newExpanded.add(index);
    }
    setExpandedSections(newExpanded);
  };

  const toggleEntry = (sectionIndex: number, entryIndex: number) => {
    const key = `${sectionIndex}-${entryIndex}`;
    const newExpanded = new Set(expandedEntries);
    if (newExpanded.has(key)) {
      newExpanded.delete(key);
    } else {
      newExpanded.add(key);
    }
    setExpandedEntries(newExpanded);
  };

  const handleDelete = async () => {
    Alert.alert(
      'Delete Work',
      `Are you sure you want to delete "${work?.name}"?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: async () => {
            try {
              const response = await fetch(`${BACKEND_URL}/api/works/${id}`, {
                method: 'DELETE',
              });
              if (response.ok) {
                router.back();
              }
            } catch (error) {
              Alert.alert('Error', 'Failed to delete work');
            }
          },
        },
      ]
    );
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.centerContainer}>
          <ActivityIndicator size="large" color="#6366f1" />
        </View>
      </SafeAreaView>
    );
  }

  if (!work) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.centerContainer}>
          <Text style={styles.errorText}>Work not found</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <View style={styles.headerInfo}>
          <Text style={styles.headerTitle} numberOfLines={1}>
            {work.name}
          </Text>
          <Text style={styles.headerSubtitle}>{work.language}</Text>
        </View>
        <TouchableOpacity onPress={handleDelete} style={styles.deleteButton}>
          <Ionicons name="trash-outline" size={24} color="#ef4444" />
        </TouchableOpacity>
      </View>

      <ScrollView style={styles.content}>
        {work.sections.map((section, sectionIndex) => (
          <View key={sectionIndex} style={styles.sectionContainer}>
            <TouchableOpacity
              style={styles.sectionHeader}
              onPress={() => toggleSection(sectionIndex)}
              activeOpacity={0.7}
            >
              <View style={styles.sectionTitleContainer}>
                <Ionicons name="folder" size={20} color="#6366f1" />
                <Text style={styles.sectionTitle}>{section.title}</Text>
                <View style={styles.entryCount}>
                  <Text style={styles.entryCountText}>{section.entries.length}</Text>
                </View>
              </View>
              <Ionicons
                name={expandedSections.has(sectionIndex) ? 'chevron-up' : 'chevron-down'}
                size={24}
                color="#9ca3af"
              />
            </TouchableOpacity>

            {expandedSections.has(sectionIndex) && (
              <View style={styles.entriesContainer}>
                {section.entries.map((entry, entryIndex) => {
                  const entryKey = `${sectionIndex}-${entryIndex}`;
                  const isExpanded = expandedEntries.has(entryKey);

                  return (
                    <View key={entryIndex} style={styles.entryCard}>
                      <TouchableOpacity
                        onPress={() => toggleEntry(sectionIndex, entryIndex)}
                        activeOpacity={0.7}
                      >
                        <View style={styles.entryHeader}>
                          <View style={styles.typeBadge}>
                            <Text style={styles.typeBadgeText}>{entry.type}</Text>
                          </View>
                          <Text style={styles.entryTitle}>{entry.title}</Text>
                        </View>
                        {!isExpanded && (
                          <Text style={styles.entryPreview} numberOfLines={2}>
                            {entry.text}
                          </Text>
                        )}
                      </TouchableOpacity>

                      {isExpanded && (
                        <View style={styles.entryContent}>
                          <Text style={styles.entryText}>{entry.text}</Text>
                          {entry.notes && (
                            <View style={styles.notesContainer}>
                              <Text style={styles.notesLabel}>Notes:</Text>
                              <Text style={styles.notesText}>{entry.notes}</Text>
                            </View>
                          )}
                        </View>
                      )}

                      <TouchableOpacity
                        style={styles.expandButton}
                        onPress={() => toggleEntry(sectionIndex, entryIndex)}
                      >
                        <Text style={styles.expandButtonText}>
                          {isExpanded ? 'Show less' : 'Read more'}
                        </Text>
                        <Ionicons
                          name={isExpanded ? 'chevron-up' : 'chevron-down'}
                          size={16}
                          color="#6366f1"
                        />
                      </TouchableOpacity>
                    </View>
                  );
                })}
              </View>
            )}
          </View>
        ))}

        <View style={styles.footer}>
          <Text style={styles.footerText}>
            {work.sections.length} {work.sections.length === 1 ? 'section' : 'sections'}
          </Text>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#111827',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#374151',
  },
  backButton: {
    marginRight: 12,
  },
  headerInfo: {
    flex: 1,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#9ca3af',
    marginTop: 2,
  },
  deleteButton: {
    marginLeft: 12,
  },
  content: {
    flex: 1,
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  errorText: {
    fontSize: 18,
    color: '#ef4444',
  },
  sectionContainer: {
    marginBottom: 16,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#1f2937',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#374151',
  },
  sectionTitleContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#ffffff',
    marginLeft: 12,
    flex: 1,
  },
  entryCount: {
    backgroundColor: '#312e81',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
    marginLeft: 8,
  },
  entryCountText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#818cf8',
  },
  entriesContainer: {
    backgroundColor: '#1f2937',
  },
  entryCard: {
    backgroundColor: '#374151',
    margin: 12,
    borderRadius: 12,
    padding: 16,
  },
  entryHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  typeBadge: {
    backgroundColor: '#312e81',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    marginRight: 8,
  },
  typeBadgeText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#818cf8',
    textTransform: 'capitalize',
  },
  entryTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#ffffff',
    flex: 1,
  },
  entryPreview: {
    fontSize: 14,
    color: '#d1d5db',
    lineHeight: 20,
  },
  entryContent: {
    marginTop: 8,
  },
  entryText: {
    fontSize: 14,
    color: '#d1d5db',
    lineHeight: 22,
  },
  notesContainer: {
    marginTop: 12,
    padding: 12,
    backgroundColor: '#1f2937',
    borderRadius: 8,
  },
  notesLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: '#9ca3af',
    marginBottom: 4,
  },
  notesText: {
    fontSize: 14,
    color: '#d1d5db',
    lineHeight: 20,
  },
  expandButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#4b5563',
  },
  expandButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#6366f1',
    marginRight: 4,
  },
  footer: {
    padding: 24,
    alignItems: 'center',
  },
  footerText: {
    fontSize: 14,
    color: '#6b7280',
  },
});
