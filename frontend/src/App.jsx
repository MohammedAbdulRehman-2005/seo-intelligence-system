import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Sidebar from './components/Sidebar';
import TopBar from './components/TopBar';

// Lazy loading route components structurally mapping explicit routing
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Seasonality = lazy(() => import('./pages/Seasonality'));
const Competitors = lazy(() => import('./pages/Competitors'));
const Calendar = lazy(() => import('./pages/Calendar'));
const Predictions = lazy(() => import('./pages/Predictions'));
const Revenue = lazy(() => import('./pages/Revenue'));
const AiRecommendations = lazy(() => import('./pages/AiRecommendations'));

// Initialize React Query client holding basic cache logic
const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            refetchOnWindowFocus: false,
            staleTime: 5 * 60 * 1000, // 5 minutes
        },
    },
});

// Generic loading fallback for Suspense
const PageLoader = () => (
    <div className="flex h-screen items-center justify-center bg-[#0d1117]">
        <div className="flex flex-col items-center gap-4">
            <div className="w-12 h-12 border-4 border-[#30363d] border-t-[#58a6ff] rounded-full animate-spin"></div>
            <p className="text-[#8b949e] font-medium tracking-wide animate-pulse">Initializing System Module...</p>
        </div>
    </div>
);

function App() {
    return (
        <QueryClientProvider client={queryClient}>
            <BrowserRouter>
                {/* Root flex-row layout: sidebar on left, main column on right */}
                <div className="flex flex-row min-h-screen w-full bg-[#0d1117] text-[#c9d1d9] font-sans">

                    {/* Static Left Sidebar — participates in normal flex flow */}
                    <Sidebar />

                    {/* Main Content Column: TopBar + scrollable page content */}
                    <div className="flex flex-col flex-1 min-w-0 overflow-hidden">

                        {/* Sticky Top Navigation Bar */}
                        <TopBar />

                        {/* Scrollable Page Content */}
                        <main className="flex-1 overflow-y-auto">
                            <Suspense fallback={<PageLoader />}>
                                <Routes>
                                    <Route path="/" element={<Dashboard />} />
                                    <Route path="/seasonality" element={<Seasonality />} />
                                    <Route path="/competitors" element={<Competitors />} />
                                    <Route path="/calendar" element={<Calendar />} />
                                    <Route path="/predictions" element={<Predictions />} />
                                    <Route path="/revenue" element={<Revenue />} />
                                    <Route path="/ai-recommendations" element={<AiRecommendations />} />
                                    <Route path="*" element={
                                        <div className="flex h-full items-center justify-center text-[#f85149] font-bold">
                                            System Module Not Found (404)
                                        </div>
                                    } />
                                </Routes>
                            </Suspense>
                        </main>

                    </div>
                </div>
            </BrowserRouter>
        </QueryClientProvider>
    );
}

export default App;
