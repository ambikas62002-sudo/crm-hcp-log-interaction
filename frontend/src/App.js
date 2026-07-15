import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout/Layout';
import HCPListPage from './pages/HCPListPage';
import HCPDetailPage from './pages/HCPDetailPage';
import LogInteractionPage from './pages/LogInteractionPage';
import InteractionDetailPage from './pages/InteractionDetailPage';
import DashboardPage from './pages/DashboardPage';

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/"                              element={<DashboardPage />} />
        <Route path="/hcps"                          element={<HCPListPage />} />
        <Route path="/hcps/:id"                      element={<HCPDetailPage />} />
        <Route path="/log-interaction"               element={<LogInteractionPage />} />
        <Route path="/log-interaction/:hcpId"        element={<LogInteractionPage />} />
        <Route path="/interactions/:id"              element={<InteractionDetailPage />} />
        <Route path="*"                              element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
