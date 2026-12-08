import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  AlertOctagon,
  BarChart3,
  Bell,
  Bot,
  ChevronDown,
  ChevronRight,
  FileClock,
  GitCompare,
  Globe,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  Moon,
  Settings,
  Sun,
  UploadCloud,
  X,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { BrandLogo } from "@/components/common/BrandLogo";
import { ConfigAlert } from "@/components/common/ConfigAlert";
import type { TranslationKey } from "@/i18n/translations";

const NAV_ITEMS: Array<{ to: string; key: TranslationKey; icon: React.FC<{ className?: string }>; end?: boolean }> = [
  { to: "/dashboard", key: "nav_overview", icon: LayoutDashboard, end: true },
  { to: "/dashboard/upload", key: "nav_upload", icon: UploadCloud },
  { to: "/dashboard/analysis", key: "nav_analysis", icon: BarChart3 },
  { to: "/dashboard/complaints", key: "nav_complaints", icon: AlertOctagon },
  { to: "/dashboard/recommendations", key: "nav_recommendations", icon: Lightbulb },
  { to: "/dashboard/comparisons", key: "nav_comparisons", icon: GitCompare },
  { to: "/dashboard/assistant", key: "nav_assistant", icon: Bot },
  { to: "/dashboard/history", key: "nav_history", icon: FileClock },
  { to: "/dashboard/settings", key: "nav_settings", icon: Settings },
];

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "te", label: "Telugu (తెలుగు)" },
  { code: "hi", label: "Hindi (हिन्दी)" },
  { code: "ta", label: "Tamil (தமிழ்)" },
  { code: "kn", label: "Kannada (ಕನ್ನಡ)" },
  { code: "ml", label: "Malayalam (മലയാളം)" },
];

export const DashboardLayout: React.FC = () => {
  const { profile, theme, toggleTheme, language, setLanguage, t, logout, health } = useAuth();
  const navigate = useNavigate();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  return (
    <div className="min-h-screen flex mint-wave-bg text-[#0F172A] dark:text-[#ECFDF9]">
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Deep Teal Gradient Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-50 h-screen w-64 shrink-0 text-white flex flex-col border-r border-white/10 transition-transform duration-200 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
        style={{
          background: "linear-gradient(180deg, #094D48 0%, #0D6E66 55%, #083E3A 100%)",
        }}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-white/15">
          <BrandLogo variant="light" size="md" showTagline />
          <button className="lg:hidden text-white/75" onClick={() => setSidebarOpen(false)}>
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                  isActive
                    ? "bg-gradient-to-r from-[#14B8A6] to-[#2DD4BF] text-white font-semibold shadow-lg shadow-teal-900/30"
                    : "text-[#D4F5EE] hover:bg-white/10 hover:text-white"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span className="flex items-center gap-3">
                    <item.icon className="w-4 h-4 shrink-0" />
                    <span>{t(item.key)}</span>
                  </span>
                  {isActive && <ChevronRight className="w-4 h-4 shrink-0 opacity-90" />}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-white/15 text-xs text-[#CCFBF1]/85">
          <p className="font-semibold text-white">{t("sidebar_tagline_title")}</p>
          <p className="mt-0.5 text-[11px] opacity-85">{t("sidebar_tagline_sub")}</p>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navigation Bar (Clean — Search bar moved strictly to Report History) */}
        <header className="sticky top-0 z-30 h-16 bg-white/75 dark:bg-[#0A201E]/85 backdrop-blur-md border-b border-[#D4EDE8] dark:border-[#1B423F] px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl hover:bg-[#E7F7F3] dark:hover:bg-[#12302D]"
            >
              <Menu className="w-5 h-5" />
            </button>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Language Selector */}
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]">
              <Globe className="w-3.5 h-3.5 text-[#0D9488]" />
              <select
                aria-label="Preferred language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="bg-transparent text-xs font-medium focus:outline-none cursor-pointer"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code} className="bg-white dark:bg-[#0C2220]">
                    {l.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              title="Toggle Light/Dark theme"
              className="p-2 rounded-full bg-white dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F] hover:border-[#0D9488] transition"
            >
              {theme === "dark" ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-[#0D7A72]" />}
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((p) => !p)}
                className="p-2 rounded-full bg-white dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F] relative"
              >
                <Bell className="w-4 h-4 text-[#0F172A] dark:text-white" />
                {!health?.llm_configured && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-amber-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-64 dashboard-card p-3 shadow-xl z-50 text-xs space-y-2">
                  <p className="font-bold text-sm">ZYRA Workspace</p>
                  <p className="text-[#5B7083]">
                    {health?.llm_configured ? "AI Engine ready for feedback analysis." : "AI configuration pending."}
                  </p>
                </div>
              )}
            </div>

            {/* User Profile Dropdown */}
            <div className="relative">
              <button
                onClick={() => setProfileMenuOpen((p) => !p)}
                className="flex items-center gap-2 pl-1.5 pr-3 py-1 rounded-full bg-white dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]"
              >
                <div className="w-7 h-7 rounded-full bg-electric-gradient text-white text-xs font-bold flex items-center justify-center">
                  {(profile?.display_name || profile?.email || "U")[0].toUpperCase()}
                </div>
                <span className="hidden md:inline text-xs font-semibold max-w-[120px] truncate">
                  {profile?.display_name || profile?.email || "Organizer"}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-[#5B7083]" />
              </button>

              {profileMenuOpen && (
                <div className="absolute right-0 mt-2 w-56 dashboard-card p-2 shadow-xl z-50 text-xs">
                  <div className="px-3 py-2 border-b border-[#D4EDE8] dark:border-[#1B423F]">
                    <p className="font-bold truncate">{profile?.display_name || "Organizer"}</p>
                    <p className="text-[#5B7083] truncate">{profile?.email}</p>
                  </div>
                  <button
                    onClick={() => {
                      setProfileMenuOpen(false);
                      navigate("/dashboard/settings");
                    }}
                    className="w-full text-left px-3 py-2 rounded-lg hover:bg-[#E7F7F3] dark:hover:bg-[#12302D] mt-1 flex items-center gap-2"
                  >
                    <Settings className="w-3.5 h-3.5" /> {t("account_settings")}
                  </button>
                  <button
                    onClick={async () => {
                      setProfileMenuOpen(false);
                      await logout();
                      navigate("/login");
                    }}
                    className="w-full text-left px-3 py-2 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/30 text-[#E35D6A] flex items-center gap-2"
                  >
                    <LogOut className="w-3.5 h-3.5" /> {t("sign_out")}
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <ConfigAlert />
          <Outlet />
        </main>
      </div>
    </div>
  );
};
