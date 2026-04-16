import { create } from 'zustand';
import { MapCapsule, HeatmapPoint } from '../types';

interface MapFilters {
  tags: string[];
  status: 'published' | 'unlocked' | null;
}

interface MapState {
  viewport: {
    latitude: number;
    longitude: number;
    latitudeDelta: number;
    longitudeDelta: number;
  };
  capsules: MapCapsule[];
  selectedCapsule: MapCapsule | null;
  capsuleSummary: any | null;
  heatmapPoints: HeatmapPoint[];
  heatmapVisible: boolean;
  filters: MapFilters;
  isLoading: boolean;
  setViewport: (v: Partial<MapState['viewport']>) => void;
  setCapsules: (capsules: MapCapsule[]) => void;
  selectCapsule: (capsule: MapCapsule | null) => void;
  setCapsuleSummary: (summary: any | null) => void;
  setHeatmapPoints: (points: HeatmapPoint[]) => void;
  toggleHeatmap: () => void;
  setFilters: (f: Partial<MapFilters>) => void;
  setLoading: (loading: boolean) => void;
  clearSelection: () => void;
}

export const useMapStore = create<MapState>((set) => ({
  viewport: {
    latitude: 31.2844,  // Default: Tongji University Jiading Campus
    longitude: 121.2147,
    latitudeDelta: 0.01,
    longitudeDelta: 0.01,
  },
  capsules: [],
  selectedCapsule: null,
  capsuleSummary: null,
  heatmapPoints: [],
  heatmapVisible: false,
  filters: { tags: [], status: null },
  isLoading: false,
  setViewport: (v) => set((s) => ({ viewport: { ...s.viewport, ...v } })),
  setCapsules: (capsules) => set({ capsules }),
  selectCapsule: (capsule) => set({ selectedCapsule: capsule, capsuleSummary: null }),
  setCapsuleSummary: (summary) => set({ capsuleSummary: summary }),
  setHeatmapPoints: (points) => set({ heatmapPoints: points }),
  toggleHeatmap: () => set((s) => ({ heatmapVisible: !s.heatmapVisible })),
  setFilters: (f) => set((s) => ({ filters: { ...s.filters, ...f } })),
  setLoading: (loading) => set({ isLoading: loading }),
  clearSelection: () => set({ selectedCapsule: null, capsuleSummary: null }),
}));
