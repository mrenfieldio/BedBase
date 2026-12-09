import {
  FiX,
  FiHome,
  FiUsers,
  FiLayers,
  FiDollarSign,
  FiPlus,
} from "react-icons/fi";
import { FiEdit2 } from "react-icons/fi";

function RoomDetailsModal({
  room,
  onClose,
  onEdit,
  onAddBed,
  onEditBed,
  onReactivateBed,
  bedLoading,
}) {
  if (!room) return null;

  const beds = room.beds || [];

  const occupiedBeds = beds.filter((bed) => bed.status === "OCCUPIED").length;

  const availableBeds = beds.filter((bed) => bed.status === "AVAILABLE").length;

  const maintenanceBeds = beds.filter(
    (bed) => bed.status === "MAINTENANCE",
  ).length;

  const activeBeds = beds.filter((bed) => bed.status !== "INACTIVE");

  const getStatusClass = (status) => {
    switch (status) {
      case "OCCUPIED":
        return "occupied";
      case "AVAILABLE":
        return "available";
      case "MAINTENANCE":
        return "maintenance";
      default:
        return "inactive";
    }
  };

  const getStatusLabel = (status) => {
    const labels = {
      OCCUPIED: "Occupied",
      AVAILABLE: "Available",
      MAINTENANCE: "Maintenance",
      INACTIVE: "Inactive",
    };

    return labels[status] || status;
  };

  const getRoomTypeLabel = (type) => {
    const labels = {
      SINGLE: "Single Sharing",
      DOUBLE: "Double Sharing",
      TRIPLE: "Triple Sharing",
      FOUR_SHARING: "Four Sharing",
    };

    return labels[type] || type;
  };

  return (
    <div className="room-modal-overlay" onClick={onClose}>
      <div
        className="room-details-modal"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="room-modal-header">
          <div>
            <h4>Room {room.room_number}</h4>
            <p>Room information and bed occupancy details</p>
          </div>

          <div className="room-details-header-actions">
            <button
              type="button"
              className="room-save-button"
              onClick={() => onEdit(room)}
            >
              <FiEdit2 />
              <span>Edit Room</span>
            </button>

            <button
              type="button"
              className="room-modal-close"
              onClick={onClose}
              aria-label="Close room details"
            >
              <FiX />
            </button>
          </div>
        </div>

        <div className="room-details-body">
          <div className="room-details-grid">
            <div className="room-detail-item">
              <FiHome />
              <div>
                <span>Floor</span>
                <strong>{room.floor || "Unassigned"}</strong>
              </div>
            </div>

            <div className="room-detail-item">
              <FiLayers />
              <div>
                <span>Room Type</span>
                <strong>{getRoomTypeLabel(room.room_type)}</strong>
              </div>
            </div>

            <div className="room-detail-item">
              <FiDollarSign />
              <div>
                <span>Monthly Rent</span>
                <strong>
                  ₹{Number(room.monthly_rent).toLocaleString("en-IN")}
                </strong>
              </div>
            </div>

            <div className="room-detail-item">
              <FiUsers />
              <div>
                <span>Bed Capacity</span>
                <strong>{room.capacity} Beds</strong>
              </div>
            </div>
          </div>

          <div className="room-details-section">
            <h5>Occupancy Overview</h5>

            <div className="room-details-stats">
              <div>
                <span>Occupied</span>
                <strong>{occupiedBeds}</strong>
              </div>

              <div>
                <span>Available</span>
                <strong>{availableBeds}</strong>
              </div>

              <div>
                <span>Maintenance</span>
                <strong>{maintenanceBeds}</strong>
              </div>
            </div>
          </div>

          <div className="room-details-section">
            <div className="bed-section-header">
              <h5>Bed Information ({activeBeds.length})</h5>

              <button
                type="button"
                className="room-save-button"
                onClick={() => onAddBed(room)}
                disabled={activeBeds.length >= room.capacity}
              >
                <FiPlus /> Add Bed
              </button>
            </div>

            <div className="room-details-bed-list">
              {beds.length === 0 ? (
                <p>No beds have been added to this room.</p>
              ) : (
                beds.map((bed) => (
                  <div className="room-details-bed" key={bed.id}>
                    <span>Bed {bed.bed_number}</span>

                    <div className="bed-item-actions">
                      <span
                        className={`bed-status ${getStatusClass(bed.status)}`}
                      >
                        {getStatusLabel(bed.status)}
                      </span>

                      {bed.status === "INACTIVE" ? (
                        <button
                          type="button"
                          className="bed-reactivate-button"
                          onClick={() => onReactivateBed?.(bed)}
                          disabled={bedLoading}
                        >
                          {bedLoading ? "Please wait..." : "Reactivate"}
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="bed-edit-button"
                          onClick={() => onEditBed?.(bed)}
                          title="Edit bed"
                        >
                          <FiEdit2 />
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* <div className="room-modal-footer">
          <button
            type="button"
            className="room-cancel-button"
            onClick={onClose}
          >
            Close
          </button>      
        </div> */}
      </div>
    </div>
  );
}

export default RoomDetailsModal;
