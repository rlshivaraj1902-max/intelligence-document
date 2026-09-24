import { useEffect, useState } from "react";

import {
  fetchCurrentUserProfile,
  getUserProfile,
  updateUserProfile,
} from "../services/authService";

const settingsHighlights = [
  { label: "Workspace", value: "Document Intelligence" },
  { label: "Storage", value: "1.8 TB active index" },
  { label: "AI model", value: "Gemini 3.6" },
  { label: "Sync status", value: "Healthy" },
];

const workspacePreferences = [
  "Semantic search enabled across all indexed files",
  "Hybrid retrieval tuned for contextual answers",
  "Secure export for PDF, DOCX, and Markdown",
  "Live indexing notifications for every upload",
];

const workspaceInsights = [
  { label: "Documents indexed", value: "24" },
  { label: "Team members", value: "07" },
  { label: "Average latency", value: "2.1 min" },
  { label: "Smart alerts", value: "03" },
];

function Settings() {
  const profile = getUserProfile();
  const [fullName, setFullName] = useState(profile.name);
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");

  useEffect(() => {
    const hydrateProfile = async () => {
      try {
        const profileFromApi = await fetchCurrentUserProfile();
        setFullName(profileFromApi.full_name || profile.name);
      } catch {
        setSaveMessage("Unable to load the latest profile details.");
      }
    };

    hydrateProfile();
  }, [profile.name]);

  const initials =
    fullName
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase() ?? "")
      .join("") || "DU";

  const handleSave = async () => {
    setSaving(true);
    setSaveMessage("");

    try {
      const updatedProfile = await updateUserProfile(fullName);
      setFullName(updatedProfile.full_name || fullName);
      setSaveMessage("Profile updated successfully.");
    } catch (error: any) {
      setSaveMessage(
        error.response?.data?.detail ?? "Unable to update profile.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-page min-h-screen p-6">
      <div className="mx-auto max-w-6xl">
        <div className="mb-8">
          <p className="eyebrow">Workspace controls</p>
          <h1 className="mt-2 text-4xl font-bold text-gray-900">Settings</h1>
          <p className="mt-2 max-w-2xl text-sm text-gray-600">
            Manage your account, workspace health, and the research workflow
            behind every document search.
          </p>
        </div>

        <div className="settings-insight-grid">
          {workspaceInsights.map((insight) => (
            <div key={insight.label} className="settings-insight-card">
              <span>{insight.label}</span>
              <strong>{insight.value}</strong>
            </div>
          ))}
        </div>

        <div className="settings-grid grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
          <section className="settings-card rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <p className="eyebrow">Account profile</p>
                <h2 className="mt-2 text-xl font-semibold text-gray-900">
                  Profile information
                </h2>
              </div>
              <div className="settings-avatar">{initials}</div>
            </div>

            <div className="space-y-4">
              <label className="block text-sm font-medium text-gray-700">
                Full name
                <input
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  type="text"
                  className="mt-2 w-full rounded-xl border border-gray-300 bg-gray-50 px-3 py-2.5 text-gray-900 outline-none ring-0 transition focus:border-indigo-400 focus:bg-white"
                />
              </label>

              <div className="rounded-xl bg-gray-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-gray-500">
                  Workspace
                </p>
                <p className="mt-2 text-lg font-semibold text-gray-900">
                  {profile.workspace}
                </p>
              </div>

              <div className="rounded-xl bg-gray-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-gray-500">
                  Email address
                </p>
                <p className="mt-2 text-lg font-semibold text-gray-900">
                  {profile.email}
                </p>
              </div>

              <button
                type="button"
                onClick={handleSave}
                disabled={saving || !fullName.trim()}
                className="rounded-xl bg-indigo-600 px-4 py-2.5 font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {saving ? "Saving..." : "Save changes"}
              </button>

              {saveMessage && (
                <p className="text-sm text-gray-600">{saveMessage}</p>
              )}
            </div>
          </section>

          <section className="settings-card rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
            <p className="eyebrow">Workspace</p>
            <h2 className="mt-2 text-xl font-semibold text-gray-900">
              System overview
            </h2>

            <div className="mt-5 space-y-3">
              {settingsHighlights.map((item) => (
                <div
                  key={item.label}
                  className="flex items-center justify-between rounded-xl border border-gray-200 bg-gray-50 px-4 py-3"
                >
                  <span className="text-sm text-gray-500">{item.label}</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {item.value}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-6 rounded-2xl bg-slate-900 p-4 text-white">
              <p className="text-xs uppercase tracking-[0.16em] text-slate-300">
                Operational pulse
              </p>
              <div className="mt-3 flex items-end justify-between">
                <div>
                  <strong className="text-3xl font-bold">7.4k</strong>
                  <p className="mt-1 text-xs text-slate-300">
                    queries processed
                  </p>
                </div>
                <span className="rounded-full bg-emerald-500/20 px-2 py-1 text-xs font-semibold text-emerald-300">
                  +12.4%
                </span>
              </div>
            </div>
          </section>
        </div>

        <section className="settings-card mt-6 rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
          <p className="eyebrow">Preferences</p>
          <h2 className="mt-2 text-xl font-semibold text-gray-900">
            Workflow preferences
          </h2>

          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-gray-200 bg-gray-50 p-4">
              <h3 className="text-sm font-semibold text-gray-900">
                Retrieval preferences
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-gray-600">
                {workspacePreferences.map((preference) => (
                  <li key={preference} className="flex gap-2">
                    <span className="mt-1 h-2 w-2 rounded-full bg-emerald-500" />
                    <span>{preference}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-gray-200 bg-gray-50 p-4">
              <h3 className="text-sm font-semibold text-gray-900">
                Security and access
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-gray-600">
                <li>2-step verification enabled</li>
                <li>Session status: Secure and active</li>
                <li>Last sync: 08 minutes ago</li>
                <li>Audit log synced to every document update</li>
              </ul>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default Settings;
