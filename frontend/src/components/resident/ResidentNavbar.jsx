
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FiMenu,
  FiBell,
  FiChevronDown,
  FiUser,
  FiSettings,
  FiLogOut,
} from "react-icons/fi";

import { getCurrentUser, logoutUser } from "../../services/authService";

function ResidentNavbar({ onMenuClick }) {
  const [residentName, setResidentName] = useState("");
  const [profileOpen, setProfileOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchResident = async () => {
      try {
        const user = await getCurrentUser();
        setResidentName(user.full_name || user.email || "Resident");
      } catch (error) {
        console.error("Unable to load resident details:", error);
      }
    };

    fetchResident();
  }, []);

  const initials = residentName
    .split(" ")
    .filter(Boolean)
    .map((word) => word[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    setProfileOpen(false);

    try {
      await logoutUser();
    } catch (error) {
      console.error("Logout API request failed:", error);
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      navigate("/login", { replace: true });
    }
  };

  return (
    <header className="resident-navbar">
      <button
        type="button"
        className="resident-navbar-menu-button"
        onClick={onMenuClick}
        aria-label="Open navigation"
      >
        <FiMenu />
      </button>

      <div className="resident-navbar-spacer" />

      <button
        type="button"
        className="resident-navbar-icon-button"
        aria-label="Notifications"
        onClick={() => navigate("/resident/notifications")}
      >
        <FiBell />
      </button>

      <div className="resident-navbar-profile-wrapper">
        <button
          type="button"
          className="resident-navbar-profile"
          onClick={() => setProfileOpen((prev) => !prev)}
          aria-expanded={profileOpen}
        >
          <div className="resident-profile-avatar">
            {initials || "RE"}
          </div>

          <span className="resident-profile-name">
            {residentName || "Loading..."}
          </span>

          <FiChevronDown className="resident-profile-chevron" />
        </button>

        {profileOpen && (
          <div className="resident-profile-dropdown">
            <button
              type="button"
              onClick={() => {
                setProfileOpen(false);
                navigate("/resident/profile");
              }}
            >
              <FiUser /> My Profile
            </button>

            <button
              type="button"
              onClick={() => {
                setProfileOpen(false);
                navigate("/resident/profile");
              }}
            >
              <FiSettings /> Settings
            </button>

            <div className="resident-dropdown-divider" />

            <button type="button" onClick={handleLogout}>
              <FiLogOut /> Logout
            </button>
          </div>
        )}
      </div>
    </header>
  );
}

export default ResidentNavbar;
