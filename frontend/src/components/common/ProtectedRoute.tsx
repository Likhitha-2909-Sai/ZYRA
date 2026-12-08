import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { BrandLogo } from "@/components/common/BrandLogo";

export const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F4FCFA] dark:bg-[#071615]">
        <div className="flex flex-col items-center gap-4">
          <BrandLogo variant="auto" size="lg" showTagline />
          <div className="w-9 h-9 rounded-full border-4 border-[#CCFBF1] border-t-[#0D9488] animate-spin" />
          <p className="text-sm text-[#5B7083] dark:text-[#99F6E4]">Loading ZYRA workspace...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
};
