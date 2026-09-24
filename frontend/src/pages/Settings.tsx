import { getUserProfile } from "../services/authService";

const settingsHighlights = [
  { label: "Workspace", value: "Document Intelligence" },
  { label: "Storage", value: "1.8 TB active index" },
  { label: "AI model", value: "Gemini 2.5 Pro" },
  { label: "Sync status", value: "Healthy" },
];

const preferences = [
  "Semantic search enabled across all indexed files",
  "Hybrid search tuned for contextual retrieval",
  "Document export ready for PDF, DOCX, and Markdown",
  "Notifications enabled for upload and index completion",
];

function Settings() {
  const profile = getUserProfile();

  return (
    <div className="settings-page min-h-screen p-6">
      <div className="mx-auto max-w-6xl">
        <div className="mb-8">
          <p className="eyebrow">Workspace controls</p>
          <h1 className="mt-2 text-4xl font-bold text-gray-900">Settings</h1>
          <p className="mt-2 max-w-2xl text-sm text-gray-600">
            Manage your account, workspace preferences, and the AI knowledge
            setup behind every document search.
          </p>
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
              <div className="settings-avatar">AM</div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="rounded-xl bg-gray-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-gray-500">
                  Full name
                </p>
                <p className="mt-2 text-lg font-semibold text-gray-900">
                  {profile.name}
                </p>
              </div>

              <div className="rounded-xl bg-gray-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-gray-500">
                  Role
                </p>
                <p className="mt-2 text-lg font-semibold text-gray-900">
                  {profile.role}
                </p>
              </div>

              <div className="rounded-xl bg-gray-50 p-4 md:col-span-2">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-gray-500">
                  Email address
                </p>
                <p className="mt-2 text-lg font-semibold text-gray-900">
                  {profile.email}
                </p>
              </div>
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
          </section>
        </div>

        <section className="settings-card mt-6 rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
          <p className="eyebrow">Preferences</p>
          <h2 className="mt-2 text-xl font-semibold text-gray-900">
            Knowledge settings
          </h2>

          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-gray-200 bg-gray-50 p-4">
              <h3 className="text-sm font-semibold text-gray-900">
                Retrieval preferences
              </h3>
              <ul className="mt-3 space-y-2 text-sm text-gray-600">
                {preferences.map((preference) => (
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
                <li>Permission level: Workspace admin</li>
                <li>Last backup: 08 minutes ago</li>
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
