
import { NavLink } from "react-router-dom";
import {
  FiHome,
  FiGrid,
  FiLayers,
  FiUsers,
  FiCreditCard,
  FiFileText,
  FiBarChart2,
  FiSettings,
  FiHelpCircle,
  FiX,
} from "react-icons/fi";
import BedBaseLogo from "../../assets/logo/BedBaseLogo";

const navigationItems = [
  {
    label: "Dashboard",
    path: "/owner/dashboard",
    icon: FiHome,
  },
  {
    label: "Properties",
    path: "/owner/properties",
    icon: FiGrid,
  },
  {
    label: "Rooms & Beds",
    path: "/owner/rooms",
    icon: FiLayers,
  },
  {
    label: "Residents",
    path: "/owner/residents",
    icon: FiUsers,
  },
  {
    label: "Rent & Payments",
    path: "/owner/payments",
    icon: FiCreditCard,
  },
  {
    label: "Expenses",
    path: "/owner/expenses",
    icon: FiFileText,
  },
  {
    label: "Reports",
    path: "/owner/reports",
    icon: FiBarChart2,
  },
];

function OwnerSidebar({ isOpen, onClose }) {
  return (
    <>
      <aside className={`owner-sidebar ${isOpen ? "sidebar-open" : ""}`}>

        <div className="sidebar-brand">
          <div className="brand-icon">
           <BedBaseLogo className="brand-icon" />
          </div>

          <span>Bedbase</span>

          <button
            className="sidebar-close"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <FiX />
          </button>
        </div>

        <div className="sidebar-content">

          <p className="sidebar-section-label">OWNER</p>

          <nav className="sidebar-navigation">
            {navigationItems.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === "/owner/dashboard"}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `sidebar-link ${isActive ? "active" : ""}`
                  }
                >
                  <Icon className="sidebar-link-icon" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>

          <div className="sidebar-divider" />

          <p className="sidebar-section-label">SETTINGS</p>

          <nav className="sidebar-navigation">
            <NavLink
              to="/owner/settings"
              onClick={onClose}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? "active" : ""}`
              }
            >
              <FiSettings className="sidebar-link-icon" />
              <span>Settings</span>
            </NavLink>

            <NavLink
              to="/owner/help"
              onClick={onClose}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? "active" : ""}`
              }
            >
              <FiHelpCircle className="sidebar-link-icon" />
              <span>Help</span>
            </NavLink>
          </nav>

        </div>

        <div className="sidebar-plan">
          <div className="plan-title">
            <span>👑</span>
            <strong>Pro Plan</strong>
          </div>

          <p>Manage subscription</p>
        </div>

      </aside>

      {isOpen && (
        <div
          className="sidebar-overlay"
          onClick={onClose}
        />
      )}
    </>
  );
}

export default OwnerSidebar;
