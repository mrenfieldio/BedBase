
import { useState } from "react";
import { Outlet } from "react-router-dom";

import ResidentNavbar from "../components/resident/ResidentNavbar";
import ResidentSidebar from "../components/resident/ResidentSidebar";
import "../styles/resident-dashboard.css";

function ResidentLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const closeSidebar = () => {
    setSidebarOpen(false);
  };

  return (
    <div className="resident-dashboard-layout">
      <ResidentSidebar
        isOpen={sidebarOpen}
        onClose={closeSidebar}
      />

      <main className="resident-main-content">
        <ResidentNavbar
          onMenuClick={() => setSidebarOpen(true)}
        />

        <div className="resident-page-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

export default ResidentLayout;
