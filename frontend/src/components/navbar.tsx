import { Link, NavLink } from "react-router-dom";
import { getUserProfile } from "../services/authService";

function Navbar() {
  const profile = getUserProfile();

  return (
    <header className="topbar">
      <Link to="/" className="brand-mark">
        <span className="brand-glyph">D</span>
        <span>Document Intelligence</span>
      </Link>

      <div className="topbar-actions">
        <NavLink to="/chat" className="topbar-link">
          <span className="status-dot" /> Live AI workspace
        </NavLink>

        <div className="topbar-profile" title={`${profile.name} · ${profile.role}`}>
          <div className="topbar-profile-avatar">{profile.name.slice(0, 2).toUpperCase()}</div>
          <div className="topbar-profile-meta">
            <strong>{profile.name}</strong>
            <span>{profile.workspace}</span>
          </div>
        </div>

        <button className="topbar-help">Help</button>
      </div>
    </header>
  );
}

export default Navbar;
