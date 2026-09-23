import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

import { getProfile, logout, type UserProfile } from "../services/authService";

function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const menuRef = useRef<HTMLDivElement>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [accountOpen, setAccountOpen] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) return;
    getProfile().then(setProfile).catch(() => setProfile(null));
  }, [location.pathname]);

  useEffect(() => {
    const closeMenu = (event: MouseEvent) => {
      if (!menuRef.current?.contains(event.target as Node)) setAccountOpen(false);
    };
    document.addEventListener("mousedown", closeMenu);
    return () => document.removeEventListener("mousedown", closeMenu);
  }, []);

  const accountLabel = profile?.email || profile?.mobile_number || "Account";
  const accountInitial = accountLabel.charAt(0).toUpperCase();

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

        <div className="account-menu" ref={menuRef}>
          <button
            className="user-chip"
            type="button"
            aria-expanded={accountOpen}
            aria-label="Open account menu"
            onClick={() => setAccountOpen((open) => !open)}
          >
            <span>{accountInitial}</span>
            <small>{accountLabel}</small>
            <b className="account-chevron">⌄</b>
          </button>

          {accountOpen && (
            <div className="account-popover">
              <div className="account-popover-heading">
                <span className="account-avatar-large">{accountInitial}</span>
                <div>
                  <strong>{profile?.email ? "Email account" : "Mobile account"}</strong>
                  <small>{accountLabel}</small>
                </div>
              </div>
              <div className="account-status">
                <span className="status-dot" /> Account verified and active
              </div>
              <button
                type="button"
                className="account-action"
                onClick={() => setAccountOpen(false)}
              >
                Profile settings <span>›</span>
              </button>
              <button
                type="button"
                className="account-action"
                onClick={() => setAccountOpen(false)}
              >
                Help center <span>›</span>
              </button>
              <button
                type="button"
                className="account-logout"
                onClick={() => {
                  logout();
                  navigate("/auth");
                }}
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

export default Navbar;
