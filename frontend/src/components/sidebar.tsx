import { NavLink } from "react-router-dom";

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-intro">
        <span className="eyebrow">Workspace</span>
        <p>Make every page of knowledge useful.</p>
      </div>
      <nav className="sidebar-nav">
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `sidebar-link${isActive ? " active" : ""}`
          }
        >
          <span className="nav-icon">⌂</span>
          <span>Dashboard</span>
        </NavLink>

        <NavLink
          to="/documents"
          className={({ isActive }) =>
            `sidebar-link${isActive ? " active" : ""}`
          }
        >
          <span className="nav-icon">◫</span>
          <span>Documents</span>
        </NavLink>

        <NavLink
          to="/chat"
          className={({ isActive }) =>
            `sidebar-link${isActive ? " active" : ""}`
          }
        >
          <span className="nav-icon">✦</span>
          <span>AI Chat</span>
        </NavLink>

        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `sidebar-link${isActive ? " active" : ""}`
          }
        >
          <span className="nav-icon">⚙</span>
          <span>Settings</span>
        </NavLink>
      </nav>
      <div className="sidebar-footer">
        <span className="footer-pulse" />
        <div>
          <strong>All systems ready</strong>
          <small>Semantic index online</small>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
