import { Link, NavLink, useNavigate } from "react-router-dom";
import { getToken, getUserProfile, logout } from "../services/authService";

function Navbar() {
  const navigate = useNavigate();
  const profile = getUserProfile();
  const isAuthenticated = !!getToken();

  const handleSignOut = () => {
    logout();
    navigate("/auth");
  };

  return (
    <header className="topbar">
      <Link to="/" className="brand-mark">
        <span className="brand-glyph">ID</span>
        <span>Intelligence document</span>
      </Link>

      <div className="topbar-actions">
        <NavLink to="/chat" className="topbar-link">
          <span className="status-dot" /> Live AI workspace
        </NavLink>

        {isAuthenticated ? (
          <>
            <div className="topbar-profile" title={profile.name}>
              <div className="topbar-profile-avatar">
                {profile.name.slice(0, 2).toUpperCase()}
              </div>
              <div className="topbar-profile-meta">
                <strong>{profile.name}</strong>
                <span>{profile.workspace}</span>
              </div>
            </div>

            <button onClick={handleSignOut} className="topbar-help">
              Sign out
            </button>
          </>
        ) : (
          <Link to="/auth" className="topbar-signin">
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}

export default Navbar;
