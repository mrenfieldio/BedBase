
import { NavLink, useNavigate } from "react-router-dom";
import {
  FiHome,
  FiKey,
  FiCreditCard,
  FiShield,
  FiTool,
  FiFileText,
  FiBell,
  FiUser,
  FiX,
  FiLogOut,
} from "react-icons/fi";

import BedBaseLogo from "../../assets/logo/BedBaseLogo";

const navigationItems = [
  { label: "Dashboard", path: "/resident/dashboard", icon: FiHome },
  { label: "My Stay", path: "/resident/my-stay", icon: FiKey },
  { label: "Rent & Payments", path: "/resident/payments", icon: FiCreditCard },
  { label: "Security Deposit", path: "/resident/security-deposit", icon: FiShield },
  { label: "Maintenance", path: "/resident/maintenance", icon: FiTool },
  { label: "Documents", path: "/resident/documents", icon: FiFileText },
  { label: "Notifications", path: "/resident/notifications", icon: FiBell },
];

function ResidentSidebar({ isOpen, onClose }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    navigate("/login", { replace: true });
  };

  return (
    <>
      <aside
        className={`resident-sidebar ${
          isOpen ? "resident-sidebar-open" : ""
        }`}
      >
        <div className="resident-sidebar-brand">
          <BedBaseLogo className="resident-brand-icon" />
          <span>Bedbase</span>

          <button
            type="button"
            className="resident-sidebar-close"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <FiX />
          </button>
        </div>

        <div className="resident-sidebar-content">
          <p className="resident-sidebar-section-label">
            RESIDENT
          </p>

          <nav className="resident-sidebar-navigation">
            {navigationItems.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === "/resident/dashboard"}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `resident-sidebar-link ${isActive ? "active" : ""}`
                  }
                >
                  <Icon className="resident-sidebar-link-icon" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>

          <div className="resident-sidebar-divider" />

          <p className="resident-sidebar-section-label">
            ACCOUNT
          </p>

          <NavLink
            to="/resident/profile"
            onClick={onClose}
            className={({ isActive }) =>
              `resident-sidebar-link ${isActive ? "active" : ""}`
            }
          >
            <FiUser className="resident-sidebar-link-icon" />
            <span>My Profile</span>
          </NavLink>
        </div>

        <div className="resident-sidebar-footer">
          <button
            type="button"
            className="resident-logout-button"
            onClick={handleLogout}
          >
            <FiLogOut />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {isOpen && (
        <div
          className="resident-sidebar-overlay"
          onClick={onClose}
        />
      )}
    </>
  );
}

export default ResidentSidebar;
