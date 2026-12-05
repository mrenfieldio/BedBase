import { useState } from "react";
import { Outlet } from "react-router-dom";
import OwnerSidebar from "../components/owner/OwnerSidebar";
import "../styles/owner-dashboard.css";
import OwnerNavbar from "../components/owner/OwnerNavbar";

function OwnerLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const closeSidebar = () => {
    setSidebarOpen(false);
  };

  return (
    <div className="owner-dashboard-layout">
      <OwnerSidebar isOpen={sidebarOpen} onClose={closeSidebar} />

      <main className="owner-main-content">
        <button
          className="mobile-menu-button"
          onClick={() => setSidebarOpen(true)}
          aria-label="Open navigation"
        >
          ☰
        </button>

        <OwnerNavbar />

        <div className="owner-page-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

export default OwnerLayout;
