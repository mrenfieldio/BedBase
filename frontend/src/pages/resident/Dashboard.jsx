import { useNavigate } from "react-router-dom";
import {
  FiCreditCard,
  FiCalendar,
  FiShield,
  FiTool,
  FiMapPin,
  FiHome,
  FiArrowRight,
} from "react-icons/fi";

import { useEffect, useState } from "react";
import { getMyStayHistory } from "../../services/stayService";

function Dashboard() {
  const navigate = useNavigate();

  const [stayHistory, setStayHistory] = useState([]);
  const [loadingStay, setLoadingStay] = useState(true);
  const [stayError, setStayError] = useState("");

  useEffect(() => {
    const fetchStayHistory = async () => {
      try {
        setLoadingStay(true);
        setStayError("");

        const response = await getMyStayHistory();

        // Supports both paginated and non-paginated DRF responses.
        const stays = Array.isArray(response)
          ? response
          : response.results || [];

        setStayHistory(stays);
      } catch (error) {
        console.error("Failed to fetch stay history:", error);
        setStayError("Unable to load your accommodation details.");
      } finally {
        setLoadingStay(false);
      }
    };

    fetchStayHistory();
  }, []);


  const currentStay = stayHistory.find((stay) =>
    ["RESERVED", "ACTIVE", "NOTICE_PERIOD"].includes(stay.status),
  );

  const getStayStatusLabel = (status) => {
    switch (status) {
      case "RESERVED":
        return "Upcoming Check-in";
      case "ACTIVE":
        return "Currently Staying";
      case "NOTICE_PERIOD":
        return "Notice Period";
      default:
        return status;
    }
  };

  const summaryCards = [
    {
      title: "Monthly Rent",
      value: "—",
      description: "Current monthly rent",
      icon: FiCreditCard,
      color: "blue",
    },
    {
      title: "Next Due Date",
      value: "—",
      description: "Upcoming rent payment",
      icon: FiCalendar,
      color: "orange",
    },
    {
      title: "Security Deposit",
      value: "—",
      description: "Your deposit balance",
      icon: FiShield,
      color: "green",
    },
    {
      title: "Open Requests",
      value: "—",
      description: "Maintenance requests",
      icon: FiTool,
      color: "purple",
    },
  ];

  const quickActions = [
    {
      title: "My Stay",
      description: "View your room and accommodation details",
      icon: FiHome,
      path: "/resident/my-stay",
    },
    {
      title: "Rent & Payments",
      description: "Check rent dues and payment history",
      icon: FiCreditCard,
      path: "/resident/payments",
    },
    {
      title: "Maintenance",
      description: "Raise or track a maintenance request",
      icon: FiTool,
      path: "/resident/maintenance",
    },
    {
      title: "Documents",
      description: "Access your important documents",
      icon: FiShield,
      path: "/resident/documents",
    },
  ];

  return (
    <div className="resident-dashboard-page">
      {/* PAGE HEADING */}
      <div className="resident-dashboard-heading">
        <div>
          <h2>Welcome back!</h2>
          <p>Here's an overview of your stay and payments.</p>
        </div>
      </div>

      {/* SUMMARY CARDS */}
      <div className="resident-summary-grid">
        {summaryCards.map((card) => {
          const Icon = card.icon;

          return (
            <div className="resident-summary-card" key={card.title}>
              <div className={`resident-summary-icon ${card.color}`}>
                <Icon />
              </div>

              <div className="resident-summary-details">
                <span className="resident-summary-title">{card.title}</span>

                <h3>{card.value}</h3>
                <p>{card.description}</p>
              </div>
            </div>
          );
        })}
      </div>

      {/* ACCOMMODATION AND RENT STATUS */}
      <div className="resident-overview-grid">
        <section className="resident-overview-card">
          <div className="resident-card-heading">
            <div>
              <h5>My Accommodation</h5>
              <p>Your current stay details</p>
            </div>

            <div className="resident-card-heading-icon">
              <FiHome />
            </div>
          </div>

          <div className="resident-accommodation-placeholder">
            {loadingStay ? (
              <p>Loading accommodation details...</p>
            ) : stayError ? (
              <p className="text-danger">{stayError}</p>
            ) : currentStay ? (
              <>
                <div className="resident-accommodation-icon">
                  <FiHome />
                </div>

                <div>
                  <h4>{currentStay.property_name}</h4>

                  <p>
                    Room: {currentStay.room_number || "—"} | Bed:{" "}
                    {currentStay.bed_number || "—"}
                  </p>

                  <p>
                    Move-in Date:{" "}
                    {new Date(currentStay.move_in_date).toLocaleDateString(
                      "en-IN",
                    )}
                  </p>

                  <p>
                    Monthly Rent: ₹
                    {Number(currentStay.monthly_rent).toLocaleString("en-IN")}
                  </p>

                  <span className="badge bg-primary">
                    {getStayStatusLabel(currentStay.status)}
                  </span>
                </div>
              </>
            ) : (
              <div>
                <h4>No Accommodation Allocated</h4>
                <p>Your PG owner has not allocated a room or bed yet.</p>
              </div>
            )}
          </div>

          <button
            className="resident-text-button"
            onClick={() => navigate("/resident/my-stay")}
          >
            View My Stay <FiArrowRight />
          </button>
        </section>

        <section className="resident-overview-card">
          <div className="resident-card-heading">
            <div>
              <h5>Rent Status</h5>
              <p>Your latest payment information</p>
            </div>

            <div className="resident-card-heading-icon">
              <FiCreditCard />
            </div>
          </div>

          <div className="resident-rent-placeholder">
            <span className="resident-rent-status-label">
              Current payment status
            </span>

            <h3>—</h3>

            <p>Payment details will appear here.</p>
          </div>

          <button
            className="resident-text-button"
            onClick={() => navigate("/resident/payments")}
          >
            View Payments <FiArrowRight />
          </button>
        </section>
      </div>

      {/* QUICK ACCESS */}
      <section className="resident-quick-access">
        <div className="resident-section-heading">
          <div>
            <h5>Quick Access</h5>
            <p>Frequently used services</p>
          </div>
        </div>

        <div className="resident-quick-access-grid">
          {quickActions.map((action) => {
            const Icon = action.icon;

            return (
              <button
                type="button"
                className="resident-quick-action-card"
                key={action.path}
                onClick={() => navigate(action.path)}
              >
                <div className="resident-quick-action-icon">
                  <Icon />
                </div>

                <div className="resident-quick-action-content">
                  <h6>{action.title}</h6>
                  <p>{action.description}</p>
                </div>

                <FiArrowRight className="resident-quick-action-arrow" />
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}

export default Dashboard;
