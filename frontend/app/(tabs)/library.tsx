import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Work {
  id: string;
  name: string;
  language: string;
  sections_count: number;
  created_at: string;
}

export default function LibraryScreen() {
  const [works, setWorks] = useState<Work[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const router = useRouter();

  const fetchWorks = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/works`);
      const data = await response.json();
      setWorks(data);
    } catch (error) {
      console.error('Error fetching works:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchWorks();
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    fetchWorks();
  };

  const renderWork = ({ item }: { item: Work }) => (
    <TouchableOpacity
      style={styles.workCard}
      onPress={() => router.push(`/work/${item.id}`)}
      activeOpacity={0.7}
    >
      <View style={styles.workIcon}>
        <Ionicons name="book" size={32} color="#6366f1" />
      </View>
      <View style={styles.workInfo}>
        <Text style={styles.workTitle}>{item.name}</Text>
        <Text style={styles.workLanguage}>{item.language}</Text>
        <Text style={styles.workMeta}>
          {item.sections_count} {item.sections_count === 1 ? 'section' : 'sections'}
        </Text>
      </View>
      <Ionicons name="chevron-forward" size={24} color="#6b7280" />
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.headerTitle}>My Library</Text>
        </View>
        <View style={styles.centerContainer}>
          <ActivityIndicator size="large" color="#6366f1" />
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>My Library</Text>
      </View>
      {works.length === 0 ? (
        <View style={styles.emptyContainer}>
          <Ionicons name="book-outline" size={64} color="#4b5563" />
          <Text style={styles.emptyTitle}>No books yet</Text>
          <Text style={styles.emptyText}>
            Upload a .docx file to get started
          </Text>
        </View>
      ) : (
        <FlatList
          data={works}
          renderItem={renderWork}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.listContainer}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              tintColor="#6366f1"
            />
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#111827',
  },
  header: {
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#374151',
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
  },
  emptyTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#ffffff',
    marginTop: 16,
  },
  emptyText: {
    fontSize: 16,
    color: '#9ca3af',
    marginTop: 8,
    textAlign: 'center',
  },
  listContainer: {
    padding: 16,
  },
  workCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1f2937',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#374151',
  },
  workIcon: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: '#312e81',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 16,
  },
  workInfo: {
    flex: 1,
  },
  workTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#ffffff',
    marginBottom: 4,
  },
  workLanguage: {
    fontSize: 14,
    color: '#9ca3af',
    marginBottom: 4,
  },
  workMeta: {
    fontSize: 12,
    color: '#6b7280',
  },
});
