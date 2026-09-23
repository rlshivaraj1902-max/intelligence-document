import { Link, NavLink } from "react-router-dom";

function Navbar() {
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

        <button className="topbar-help">Help</button>
      </div>
    </header>
  );
}

export default Navbar;
