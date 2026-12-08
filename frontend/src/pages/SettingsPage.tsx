import React, { useEffect, useState } from "react";
import { Save, Settings } from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";

export const SettingsPage: React.FC = () => {
  const { profile, theme, toggleTheme, setLanguage, t, refreshProfile } = useAuth();
  const { notify } = useToast();

  const [displayName, setDisplayName] = useState(profile?.display_name || "");
  const [username, setUsername] = useState(profile?.username || "");
  const [prefLang, setPrefLang] = useState(profile?.preferred_language || "en");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (profile) {
      setDisplayName(profile.display_name || "");
      setUsername(profile.username || "");
      setPrefLang(profile.preferred_language || "en");
    }
  }, [profile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put("/settings", {
        display_name: displayName,
        username: username.trim() || null,
        preferred_language: prefLang,
        theme_preference: theme,
      });
      setLanguage(prefLang);
      await refreshProfile();
      notify("Settings updated", undefined, "success");
    } catch (err) {
      notify("Could not update settings", extractApiError(err), "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-extrabold flex items-center gap-2">
          <Settings className="w-6 h-6 text-[#0D9488]" /> {t("settings_title")}
        </h1>
        <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
          Manage your profile, preferred website/chatbot language, and appearance.
        </p>
      </div>

      <form onSubmit={handleSave} className="dashboard-card p-6 space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Display Name</label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Username (Optional)</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="workshop_admin"
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">{t("preferred_language")}</label>
            <select
              value={prefLang}
              onChange={(e) => {
                setPrefLang(e.target.value);
                setLanguage(e.target.value);
              }}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            >
              <option value="en">English</option>
              <option value="te">Telugu (తెలుగు)</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="ta">Tamil (தமிழ்)</option>
              <option value="kn">Kannada (ಕನ್ನಡ)</option>
              <option value="ml">Malayalam (മലയാളം)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Dashboard Theme</label>
            <button
              type="button"
              onClick={toggleTheme}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm font-semibold text-left"
            >
              Current: {theme === "dark" ? "Dark Mode" : "Light Mode"} (Click to toggle)
            </button>
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center gap-2"
        >
          <Save className="w-4 h-4" /> {saving ? "Saving..." : t("save_settings")}
        </button>
      </form>
    </div>
  );
};
