import { Link } from "react-router-dom";

function Navbar() {
  return (
    <header className="h-16 border-b bg-white px-6 flex items-center justify-between">
      <Link
        to="/"
        className="text-xl font-bold text-gray-900"
      >
        Document Intelligence
      </Link>

      <div className="flex items-center gap-4">
        <Link
          to="/chat"
          className="text-sm font-medium text-blue-600 hover:text-blue-700"
        >
          Chat
        </Link>

        <button className="text-sm text-gray-600 hover:text-gray-900">
          Help
        </button>

        <div className="h-9 w-9 rounded-full bg-gray-200 flex items-center justify-center">
          U
        </div>
      </div>
    </header>
  );
}

export default Navbar;
