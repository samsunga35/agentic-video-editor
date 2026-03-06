/**
 * Agentic Video Editor - Main Application
 * 
 * A full-stack AI-powered video editing system with:
 * - Document upload and scene generation
 * - Modular scene editing with selective regeneration
 * - Background job processing
 * - Video export and preview
 */

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from '@/components/ui/sonner';
import { UploadPage } from '@/pages/UploadPage';
import { SceneEditorPage } from '@/pages/SceneEditorPage';
import './App.css';

// Create React Query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 2,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <div className="min-h-screen bg-gray-50">
          <Routes>
            <Route path="/" element={<UploadPage />} />
            <Route path="/editor" element={<SceneEditorPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
        <Toaster position="top-right" />
      </Router>
    </QueryClientProvider>
  );
}

export default App;
