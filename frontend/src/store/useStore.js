import { create } from 'zustand';

export const useStore = create((set) => ({
    dashboard: null,
    competitors: [],
    keywords: [],
    seasonality: [],
    calendar: null,
    mlStatus: [],
    currentTrend: null,

    isLoading: {
        dashboard: false,
        competitors: false,
        keywords: false,
        seasonality: false,
        calendar: false,
        mlStatus: false,
        currentTrend: false,
    },

    errors: {
        dashboard: null,
        competitors: null,
        keywords: null,
        seasonality: null,
        calendar: null,
        mlStatus: null,
        currentTrend: null,
    },

    // Actions
    setDashboard: (data) => set({ dashboard: data }),
    setCompetitors: (data) => set({ competitors: data }),
    setKeywords: (data) => set({ keywords: data }),
    setSeasonality: (data) => set({ seasonality: data }),
    setCalendar: (data) => set({ calendar: data }),
    setMLStatus: (data) => set({ mlStatus: data }),
    setCurrentTrend: (data) => set({ currentTrend: data }),

    setLoading: (key, isLoading) =>
        set((state) => ({
            isLoading: { ...state.isLoading, [key]: isLoading }
        })),

    setError: (key, error) =>
        set((state) => ({
            errors: { ...state.errors, [key]: error }
        }))
}));
