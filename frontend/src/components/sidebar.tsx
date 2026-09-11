import { Link } from "react-router-dom";

function Sidebar() {
  return (
    <aside className="w-64 min-h-[calc(100vh-4rem)] border-r bg-white p-4">
      <nav className="space-y-2">
        <Link
          to="/"
          className="block rounded-lg px-4 py-3 text-gray-700 hover:bg-gray-100"
        >
          Dashboard
        </Link>

        <Link
          to="/documents"
          className="block rounded-lg px-4 py-3 text-gray-700 hover:bg-gray-100"
        >
          Documents
        </Link>

        <Link
          to="/chat"
          className="block rounded-lg px-4 py-3 text-gray-700 hover:bg-gray-100"
        >
          AI Chat
        </Link>

        <Link
          to="/settings"
          className="block rounded-lg px-4 py-3 text-gray-700 hover:bg-gray-100"
        >
          Settings
        </Link>
      </nav>
    </aside>
  );
}

export default Sidebar;
