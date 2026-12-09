import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FiUsers, FiSearch, FiRefreshCw, FiPlus } from "react-icons/fi";
import AllocateResidentModal from "./AllocateResidentModal";
import AddResidentModal from "./AddResidentModal";
import "./residents.css";
import {
  getOwnerResidents,
  getOwnerResidentSummary,
} from "../../services/residentService";

import {
  checkInResident,
  checkOutResident,
  getStayById,
} from "../../services/stayService";

function Residents() {
  const [residents, setResidents] = useState([]);
  const [searchParams] = useSearchParams();
  const [processingStayId, setProcessingStayId] = useState(null);
  // Read the global property selection from the URL
  const propertyId = searchParams.get("property_id");
  const [showAddModal, setShowAddModal] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [showAllocateModal, setShowAllocateModal] = useState(false);
  const [selectedResident, setSelectedResident] = useState(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [summary, setSummary] = useState({
    total_residents: 0,
    active: 0,
    notice_period: 0,
    reserved: 0,
    completed: 0,
    cancelled: 0,
    currently_staying: 0,
    registered_not_allocated: 0,
  });

  // Load resident summary whenever the navbar property changes
  useEffect(() => {
    const loadSummary = async () => {
      try {
        const filters = {};

        if (propertyId) {
          filters.property_id = propertyId;
        }

        const data = await getOwnerResidentSummary(filters);

        setSummary(data);
      } catch (err) {
        console.error("Unable to load resident summary:", err);
      }
    };

    loadSummary();
  }, [propertyId]);

  // Load residents when property or filters change
  useEffect(() => {
    const loadResidents = async () => {
      try {
        setLoading(true);
        setError("");

        const filters = {};

        if (propertyId) {
          filters.property_id = propertyId;
        }

        if (search.trim()) {
          filters.search = search.trim();
        }

        if (status) {
          filters.status = status;
        }

        const data = await getOwnerResidents(filters);

        setResidents(Array.isArray(data) ? data : data.results || []);
      } catch (err) {
        setError(err.response?.data?.detail || "Unable to load residents.");
      } finally {
        setLoading(false);
      }
    };

    loadResidents();
  }, [propertyId, search, status]);

  const handleRefresh = () => {
    const filters = {};

    if (propertyId) filters.property_id = propertyId;
    if (search.trim()) filters.search = search.trim();
    if (status) filters.status = status;

    setLoading(true);
    setError("");

    getOwnerResidents(filters)
      .then((data) => {
        setResidents(Array.isArray(data) ? data : data.results || []);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Unable to load residents.");
      })
      .finally(() => setLoading(false));
  };

  const handleInvitationSuccess = async () => {
    setShowAddModal(false);

    setSuccessMessage("Resident invitation sent successfully.");

    handleRefresh();

    const filters = {};

    if (propertyId) {
      filters.property_id = propertyId;
    }

    try {
      const data = await getOwnerResidentSummary(filters);
      setSummary(data);
    } catch (err) {
      console.error("Unable to refresh resident summary:", err);
    }

    setTimeout(() => {
      setSuccessMessage("");
    }, 4000);
  };

  const handleAllocationSuccess = async () => {
    setShowAllocateModal(false);
    setSelectedResident(null);

    setSuccessMessage("Resident bed allocated successfully.");

    handleRefresh();

    try {
      const filters = {};

      if (propertyId) {
        filters.property_id = propertyId;
      }

      const data = await getOwnerResidentSummary(filters);
      setSummary(data);
    } catch (err) {
      console.error("Unable to refresh resident summary:", err);
    }

    setTimeout(() => {
      setSuccessMessage("");
    }, 4000);
  };

  const handleCheckIn = async (stayId) => {
  try {
    setProcessingStayId(stayId);
    setError("");

    await checkInResident(stayId);

    handleRefresh();

    const filters = {};
    if (propertyId) filters.property_id = propertyId;

    const data = await getOwnerResidentSummary(filters);
    setSummary(data);
  } catch (err) {
    setError(
      err.response?.data?.detail || "Unable to check in resident."
    );
  } finally {
    setProcessingStayId(null);
  }
};

  const handleCheckOut = async (stayId) => {
  try {
    setProcessingStayId(stayId);
    setError("");

    await checkOutResident(stayId);

    handleRefresh();

    const filters = {};
    if (propertyId) filters.property_id = propertyId;

    const data = await getOwnerResidentSummary(filters);
    setSummary(data);
  } catch (err) {
    setError(
      err.response?.data?.detail || "Unable to check out resident."
    );
  } finally {
    setProcessingStayId(null);
  }
  
};
const formatStatus = (value) => {
  if (!value) return "—";

  return value
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (char) => char.toUpperCase());
};

  return (
    <div className="residents-page">
      {/* Page Header */}
      {/* Page Header */}
      <div className="residents-header">
        <div>
          <h2>Residents</h2>
          <p>Manage residents staying in your properties.</p>
        </div>

        <button
          type="button"
          className="residents-add-button"
          onClick={() => setShowAddModal(true)}
        >
          <FiPlus />
          Add Resident
        </button>
      </div>
      {/* {successMessage && (
        <div className="alert alert-success py-2" role="status">
          {successMessage}
        </div>
      )} */}

      {showAddModal && (
        <AddResidentModal
          selectedPropertyId={propertyId}
          onClose={() => setShowAddModal(false)}
          onSuccess={handleInvitationSuccess}
        />
      )}

      {showAllocateModal && selectedResident && (
        <AllocateResidentModal
          resident={selectedResident}
          selectedPropertyId={propertyId}
          onClose={() => {
            setShowAllocateModal(false);
            setSelectedResident(null);
          }}
          onSuccess={handleAllocationSuccess}
        />
      )}

      {/* Resident Summary Cards */}
      <div className="residents-summary">
        <div className="resident-summary-card">
          <div className="resident-summary-icon total">
            <FiUsers />
          </div>
          <div>
            <p>Total Residents</p>
            <h3>{summary.total_residents}</h3>
            <span>Across selected properties</span>
          </div>
        </div>

        <div className="resident-summary-card">
          <div className="resident-summary-icon active">
            <FiUsers />
          </div>
          <div>
            <p>Active Residents</p>
            <h3>{summary.currently_staying}</h3>
            <span>Residents currently checked in</span>
          </div>
        </div>

        <div className="resident-summary-card">
          <div className="resident-summary-icon notice">
            <FiUsers />
          </div>
          <div>
            <p>Notice Period</p>
            <h3>{summary.notice_period}</h3>
            <span>Preparing to move out</span>
          </div>
        </div>

        <div className="resident-summary-card">
          <div className="resident-summary-icon reserved">
            <FiUsers />
          </div>
          <div>
            <p>Reserved</p>
            <h3>{summary.reserved}</h3>
            <span>Upcoming check-ins</span>
          </div>
        </div>

        <div className="resident-summary-card">
          <div className="resident-summary-icon total">
            <FiUsers />
          </div>

          <div>
            <p>Not Allocated</p>
            <h3>{summary.registered_not_allocated}</h3>
            <span>Registered residents awaiting allocation</span>
          </div>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="residents-toolbar">
        <div className="residents-search">
          <FiSearch />
          <input
            type="search"
            placeholder="Search name, email or phone..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="residents-status-filter">
          <select
            className="form-select"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">Current Residents</option>
            <option value="ACTIVE">Active</option>
            <option value="NOTICE_PERIOD">Notice Period</option>
            <option value="RESERVED">Reserved</option>
            <option value="REGISTERED_NOT_ALLOCATED">
              Registered – Not Allocated
            </option>
            <option value="COMPLETED">Completed</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>

        <button
          type="button"
          className="residents-refresh-button"
          onClick={handleRefresh}
          disabled={loading}
          aria-label="Refresh residents"
        >
          <FiRefreshCw />
        </button>
      </div>

      {/* Residents Table */}
      <div className="residents-content">
        {loading ? (
          <p className="residents-message">Loading residents...</p>
        ) : error ? (
          <p className="residents-error">{error}</p>
        ) : residents.length === 0 ? (
          <div className="residents-empty">
            <FiUsers />
            <h4>No residents found</h4>
            <p>Residents associated with this property will appear here.</p>
          </div>
        ) : (
          <div className="residents-table-wrapper">
            <table className="table residents-table">
              <thead>
                <tr>
                  <th>Resident</th>
                  <th>Contact</th>
                  <th>Property</th>
                  <th>Room / Bed</th>
                  <th>Move-in Date</th>
                  <th>Stay Status</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {residents.map((resident) => (
                  <tr key={resident.id}>
                    <td>
                      <strong>{resident.full_name || "—"}</strong>
                    </td>

                    <td>
                      <div>{resident.email || "—"}</div>
                      <small>{resident.phone || "—"}</small>
                    </td>

                    <td>{resident.property_name || "—"}</td>

                    <td>
                      {resident.room_number || "—"}
                      {" / "}
                      {resident.bed_number || "—"}
                    </td>

                    <td>{resident.move_in_date || "—"}</td>

                    <td>
                      <span
                        className={`resident-status ${resident.stay_status?.toLowerCase() || ""}`}
                      >
                        {formatStatus(resident.stay_status)}
                      </span>
                    </td>
                    <td>
                      <div className="d-flex gap-2 flex-wrap">
                        {resident.stay_status ===
                          "REGISTERED_NOT_ALLOCATED" && (
                          <button
                            type="button"
                            className="btn btn-sm btn-primary"
                            onClick={() => {
                              setSelectedResident(resident);
                              setShowAllocateModal(true);
                            }}
                          >
                            Allocate Bed
                          </button>
                        )}

                        {resident.stay_status === "RESERVED" && (
                          <button
                            type="button"
                            className="btn btn-sm btn-success"
                            disabled={
                              !resident.stay_id ||
                              processingStayId === resident.stay_id
                            }
                            onClick={() => handleCheckIn(resident.stay_id)}
                          >
                            {processingStayId === resident.stay_id
                              ? "Processing..."
                              : "Check In"}
                          </button>
                        )}

                        {["ACTIVE", "NOTICE_PERIOD"].includes(
                          resident.stay_status,
                        ) && (
                          <button
                            type="button"
                            className="btn btn-sm btn-danger"
                            disabled={
                              !resident.stay_id ||
                              processingStayId === resident.stay_id
                            }
                            onClick={() => handleCheckOut(resident.stay_id)}
                          >
                            {processingStayId === resident.stay_id
                              ? "Processing..."
                              : "Check Out"}
                          </button>
                        )}

                        {["COMPLETED", "CANCELLED"].includes(
                          resident.stay_status,
                        ) && (
                          <span className="text-muted small">No actions</span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default Residents;
