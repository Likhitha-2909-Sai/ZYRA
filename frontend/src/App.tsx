import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "@/contexts/AuthContext";
import { ToastProvider } from "@/contexts/ToastContext";
import { ProtectedRoute } from "@/components/common/ProtectedRoute";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { FloatingZyraAssistant } from "@/components/chatbot/FloatingZyraAssistant";
import { CookieBanner } from "@/components/common/CookieBanner";
import { LandingPage } from "@/pages/LandingPage";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "@/pages/AuthPages";
import { OverviewPage } from "@/pages/OverviewPage";
import { UploadPage } from "@/pages/UploadPage";
import { AnalysisDashboardPage } from "@/pages/AnalysisDashboardPage";
import { ComplaintsPage } from "@/pages/ComplaintsPage";
import { RecommendationsPage } from "@/pages/RecommendationsPage";
import { ComparisonPage } from "@/pages/ComparisonPage";
import { AssistantPage } from "@/pages/AssistantPage";
import { HistoryPage } from "@/pages/HistoryPage";
import { SettingsPage } from "@/pages/SettingsPage";

export const App: React.FC = () => {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/verify-email" element={<Navigate to="/dashboard" replace />} />

            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<OverviewPage />} />
              <Route path="upload" element={<UploadPage />} />
              <Route path="events" element={<Navigate to="/dashboard/upload" replace />} />
              <Route path="analysis" element={<AnalysisDashboardPage />} />
              <Route path="themes" element={<Navigate to="/dashboard/analysis" replace />} />
              <Route path="complaints" element={<ComplaintsPage />} />
              <Route path="recommendations" element={<RecommendationsPage />} />
              <Route path="comparisons" element={<ComparisonPage />} />
              <Route path="assistant" element={<AssistantPage />} />
              <Route path="voice" element={<Navigate to="/dashboard/assistant" replace />} />
              <Route path="history" element={<HistoryPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <FloatingZyraAssistant />
          <CookieBanner />
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
};

export default App;
