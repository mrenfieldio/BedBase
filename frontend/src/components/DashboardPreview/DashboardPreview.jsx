
import {
  FaHouse,
  FaBuilding,
  FaBed,
  FaUsers,
  FaWallet,
  FaChartLine,
  FaGear,
  FaBell,
  FaArrowRight,
  FaCircleCheck
} from "react-icons/fa6";

import "./DashboardPreview.css";

function DashboardPreview() {

  const menuItems = [
    { icon: <FaChartLine />, label: "Dashboard" },
    { icon: <FaBuilding />, label: "Properties" },
    { icon: <FaBed />, label: "Rooms" },
    { icon: <FaUsers />, label: "Residents" },
    { icon: <FaWallet />, label: "Payments" },
    { icon: <FaChartLine />, label: "Reports" },
    { icon: <FaGear />, label: "Settings" }
  ];

  const stats = [
    {
      icon: <FaUsers />,
      label: "Residents",
      value: "124",
      color: "blue"
    },
    {
      icon: <FaBed />,
      label: "Rooms",
      value: "48",
      color: "blue"
    },
    {
      icon: "₹",
      label: "Monthly Revenue",
      value: "₹2.4L",
      color: "green"
    },
    {
      icon: <FaWallet />,
      label: "Pending Rent",
      value: "₹35K",
      color: "orange"
    }
  ];

  const benefits = [
    "Centralized and easy-to-use platform",
    "Real-time payment tracking",
    "Role-based access for all users",
    "Detailed financial and occupancy reports"
  ];

  return (
   <section className="dashboard-section" id="dashboard-preview">

      <div className="container">

        <div className="row align-items-center g-5">

          {/* Left: Dashboard mockup */}
          <div className="col-lg-7">

            <div className="dashboard-mockup">

              <aside className="mock-sidebar">

                <div className="mock-brand">
                  <FaHouse />
                  <span>PG Management</span>
                </div>

                <div className="mock-menu">

                  {menuItems.map((item, index) => (
                    <div
                      className={`mock-menu-item ${
                        index === 0 ? "selected" : ""
                      }`}
                      key={item.label}
                    >
                      {item.icon}
                      <span>{item.label}</span>
                    </div>
                  ))}

                </div>

              </aside>

              <div className="mock-content">

                <div className="mock-topbar">
                  <div>
                    <h4>Dashboard</h4>
                    <p>Welcome back, Owner!</p>
                  </div>

                  <FaBell />
                </div>

                {/* Statistics */}
                <div className="mock-stats">

                  {stats.map((stat) => (
                    <div className="mock-stat-card" key={stat.label}>

                      <div className={`mock-stat-icon ${stat.color}`}>
                        {stat.icon}
                      </div>

                      <div>
                        <h5>{stat.value}</h5>
                        <span>{stat.label}</span>
                      </div>

                    </div>
                  ))}

                </div>

                {/* Chart preview */}
                <div className="mock-chart-area">

                  <div className="mock-chart-card">
                    <h6>Monthly Revenue</h6>

                    <svg
                      viewBox="0 0 300 120"
                      className="revenue-chart"
                      role="img"
                      aria-label="Illustrative increasing monthly revenue chart"
                    >
                      <defs>
                        <linearGradient
                          id="revenueFill"
                          x1="0" y1="0" x2="0" y2="1"
                        >
                          <stop offset="0%" stopColor="#3B82F6" stopOpacity=".3"/>
                          <stop offset="100%" stopColor="#3B82F6" stopOpacity="0"/>
                        </linearGradient>
                      </defs>

                      <path
                        d="M5 100 L45 80 L85 88 L125 50 L165 62 L205 35 L245 45 L295 10 L295 110 L5 110 Z"
                        fill="url(#revenueFill)"
                      />

                      <polyline
                        points="5,100 45,80 85,88 125,50 165,62 205,35 245,45 295,10"
                        fill="none"
                        stroke="#0755D9"
                        strokeWidth="3"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>

                  </div>

                  <div className="mock-chart-card">
                    <h6>Room Occupancy</h6>

                    <div className="occupancy-chart">
                      <div className="occupancy-circle">
                        <strong>85%</strong>
                      </div>

                      <div className="occupancy-labels">
                        <span>● Occupied</span>
                        <span>● Vacant</span>
                      </div>
                    </div>

                  </div>

                </div>

              </div>

            </div>

          </div>

          {/* Right: Description */}
          <div className="col-lg-5">

            <div className="dashboard-info">

              <span className="dashboard-badge">
                WHY CHOOSE OUR PLATFORM?
              </span>

              <h2>
                A Smarter Way to Manage
                Your <span>PG Business</span>
              </h2>

              <p>
                Manage your entire PG operation from
                one centralized platform. Save time,
                reduce manual work, and stay updated.
              </p>

              <ul>
                {benefits.map((benefit, index) => (
                  <li key={index}>
                    <FaCircleCheck />
                    {benefit}
                  </li>
                ))}
              </ul>

              <a href="/register" className="dashboard-cta">
                Get Started Today
                <FaArrowRight />
              </a>

            </div>

          </div>

        </div>

      </div>

    </section>
  );
}

export default DashboardPreview;
