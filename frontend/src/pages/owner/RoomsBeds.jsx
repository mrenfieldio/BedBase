import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  FiPlus,
  FiUsers,
  FiHome,
  FiGrid,
  FiCalendar,
  FiCheckCircle,
  FiTool,
  FiActivity,
} from "react-icons/fi";
import AddRoomModal from "./AddRoomModal";
import {
  getFloorSummary,
  getRoomsByFloor,
  getBedsByRoom,
  createBed,
  reactivateBed,
} from "../../services/roomService";
import RoomDetailsModal from "./RoomDetailsModal";
import "./rooms-beds.css";
import EditRoomModal from "./EditRoomModal";
import EditBedModal from "./EditBedModal";

function RoomsBeds() {
  const [searchParams] = useSearchParams();
  const propertyId = searchParams.get("property_id");
  const [showAddRoom, setShowAddRoom] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [floorData, setFloorData] = useState(null);
  const [rooms, setRooms] = useState([]);
  const [selectedBed, setSelectedBed] = useState(null);
  const [showEditBed, setShowEditBed] = useState(false);
  const [bedToReactivate, setBedToReactivate] = useState(null);
  const [reactivatingBed, setReactivatingBed] = useState(false);
  const [reactivateError, setReactivateError] = useState("");
  const [showAddBed, setShowAddBed] = useState(false);
  const [bedError, setBedError] = useState("");
  const [bedLoading, setBedLoading] = useState(false);
  const [showEditRoom, setShowEditRoom] = useState(false);
  const [selectedRoom, setSelectedRoom] = useState(null);
  const [selectedFloor, setSelectedFloor] = useState("");
  const [loading, setLoading] = useState(false);
  const [roomsLoading, setRoomsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!propertyId) {
      setFloorData(null);
      setRooms([]);
      setSelectedFloor("");
      setError("");
      return;
    }

    const fetchFloorSummary = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await getFloorSummary(propertyId);

        setFloorData(data);

        setSelectedFloor((previousFloor) => {
          const floorExists = data.floors?.some(
            (floor) => floor.floor === previousFloor,
          );

          return floorExists ? previousFloor : data.floors?.[0]?.floor || "";
        });
      } catch (err) {
        console.error("Unable to fetch floor summary:", err);
        setError("Unable to load floor information.");
        setFloorData(null);
      } finally {
        setLoading(false);
      }
    };

    fetchFloorSummary();
  }, [propertyId, refreshKey]);

  useEffect(() => {
    if (!propertyId || !selectedFloor) {
      setRooms([]);
      return;
    }

    let isActive = true;

    const fetchRooms = async () => {
      try {
        setRoomsLoading(true);
        setError("");

        const data = await getRoomsByFloor(propertyId, selectedFloor);

        if (isActive) {
          setRooms(data);
        }
      } catch (err) {
        if (isActive) {
          console.error("Unable to fetch rooms:", err);
          setError("Unable to load rooms.");
          setRooms([]);
        }
      } finally {
        if (isActive) {
          setRoomsLoading(false);
        }
      }
    };

    fetchRooms();

    return () => {
      isActive = false;
    };
  }, [propertyId, selectedFloor, refreshKey]);

  const currentFloor = floorData?.floors?.find(
    (floor) => floor.floor === selectedFloor,
  );

  const summaryCards = currentFloor
    ? [
        {
          label: "Total Rooms",
          value: currentFloor.total_rooms,
          icon: FiGrid,
          color: "blue",
        },
        {
          label: "Total Beds",
          value: currentFloor.total_beds,
          icon: FiHome,
          color: "purple",
        },
        {
          label: "Occupied Beds",
          value: currentFloor.occupied_beds,
          icon: FiUsers,
          color: "green",
        },
        {
          label: "Reserved Beds",
          value: currentFloor.reserved_beds,
          icon: FiCalendar,
          color: "orange",
        },
        {
          label: "Available Beds",
          value: currentFloor.available_beds,
          icon: FiCheckCircle,
          color: "blue",
        },
        {
          label: "Maintenance Beds",
          value: currentFloor.maintenance_beds,
          icon: FiTool,
          color: "red",
        },
      ]
    : [];

  const occupancyPercentage = currentFloor?.total_beds
    ? Math.round((currentFloor.occupied_beds / currentFloor.total_beds) * 100)
    : 0;

  const getBedStatusClass = (status) => {
    switch (status) {
      case "OCCUPIED":
        return "occupied";
      case "RESERVED":
        return "reserved";
      case "AVAILABLE":
        return "available";
      case "MAINTENANCE":
        return "maintenance";
      default:
        return "";
    }
  };

  const getBedStatusLabel = (status) => {
    switch (status) {
      case "OCCUPIED":
        return "Occupied";
      case "RESERVED":
        return "Reserved";
      case "AVAILABLE":
        return "Available";
      case "MAINTENANCE":
        return "Maintenance";
      default:
        return status;
    }
  };

  const handleAddBed = async (room) => {
    try {
      setBedError("");
      setBedLoading(true);

      const beds = await getBedsByRoom(room.id);

      const activeBeds = beds.filter((bed) => bed.status !== "INACTIVE");

      if (activeBeds.length >= room.capacity) {
        setBedError("This room has reached its maximum bed capacity.");
        return;
      }

      const existingNumbers = beds.map((bed) => Number(bed.bed_number));
      let nextBedNumber = 1;

      while (existingNumbers.includes(nextBedNumber)) {
        nextBedNumber++;
      }

      await createBed({
        room: room.id,
        bed_number: String(nextBedNumber),
        status: "AVAILABLE",
      });

      setSelectedRoom(null);
      setShowAddBed(false);
      setRefreshKey((previous) => previous + 1);
    } catch (err) {
      console.error("Unable to add bed:", err);

      setBedError(
        err.response?.data?.room?.[0] ||
          err.response?.data?.detail ||
          "Unable to add bed. Please try again.",
      );
    } finally {
      setBedLoading(false);
    }
  };

  // Open the reactivation confirmation modal
  const handleReactivateBed = (bed) => {
    setReactivateError("");
    setBedToReactivate(bed);
  };

  // Confirm bed reactivation
  const confirmReactivateBed = async () => {
    if (!bedToReactivate) return;

    try {
      setReactivateError("");
      setReactivatingBed(true);

      await reactivateBed(bedToReactivate.id);

      setBedToReactivate(null);
      setSelectedRoom(null);
      setRefreshKey((previous) => previous + 1);
    } catch (err) {
      console.error("Unable to reactivate bed:", err);

      setReactivateError(
        err.response?.data?.status?.[0] ||
          err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to reactivate bed. Please try again.",
      );
    } finally {
      setReactivatingBed(false);
    }
  };

  return (
    <div className="rooms-beds-page">
      {!propertyId && (
        <div className="rooms-beds-empty">
          <h5>Select a property</h5>
          <p>
            Choose an individual property from the navbar to manage its rooms
            and beds.
          </p>
        </div>
      )}

      {loading && <p>Loading floor information...</p>}

      {error && <div className="alert alert-danger">{error}</div>}

      {propertyId && !loading && floorData && (
        <>
          <div className="rooms-beds-property-heading">
            <div className="property-heading-info">
              <h4>{floorData.property.name}</h4>
              <p>Manage your rooms and bed availability</p>
            </div>

            <button
              type="button"
              className="rooms-add-button"
              onClick={() => setShowAddRoom(true)}
            >
              <FiPlus />
              Add Room
            </button>
          </div>

          {floorData.floors.length === 0 ? (
            <div className="rooms-beds-empty">
              <h5>No floors or rooms found</h5>
              <p>Add your first room to start managing beds.</p>
            </div>
          ) : (
            <>
              {currentFloor && (
                <div className="rooms-overview">
                  <div className="rooms-overview-heading">
                    <div>
                      <h4>Floor Overview</h4>
                      <p>Room availability and occupancy summary</p>
                    </div>

                    <div className="occupancy-indicator">
                      <FiActivity />
                      <span>{occupancyPercentage}% Occupancy</span>
                    </div>
                  </div>

                  <div className="rooms-beds-summary">
                    {summaryCards.map((card) => {
                      const Icon = card.icon;

                      return (
                        <div
                          className={`summary-card summary-${card.color}`}
                          key={card.label}
                        >
                          <div className="summary-card-top">
                            <span className="summary-card-icon">
                              <Icon />
                            </span>

                            <span className="summary-card-label">
                              {card.label}
                            </span>
                          </div>

                          <strong>{card.value ?? 0}</strong>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              <div className="rooms-floor-rooms-row">
                <div className="rooms-beds-floor-selector">
                  <label htmlFor="floorSelect">Select Floor</label>

                  <select
                    id="floorSelect"
                    className="form-select"
                    value={selectedFloor}
                    onChange={(event) => setSelectedFloor(event.target.value)}
                  >
                    {floorData.floors.map((floor) => (
                      <option key={floor.floor} value={floor.floor}>
                        {floor.floor === "Unassigned"
                          ? "Unassigned"
                          : `Floor ${floor.floor}`}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="rooms-section-heading">
                  <div>
                    <h4>
                      {selectedFloor === "Unassigned"
                        ? "Unassigned Rooms"
                        : `Floor ${selectedFloor} Rooms`}
                    </h4>
                    <p>{rooms.length} rooms found</p>
                  </div>
                </div>
              </div>

              <div className="rooms-content-wrapper" aria-busy={roomsLoading}>
                {roomsLoading && rooms.length > 0 && (
                  <div className="rooms-updating-indicator">
                    <span className="spinner-border spinner-border-sm" />
                    Updating rooms...
                  </div>
                )}

                {rooms.length === 0 ? (
                  roomsLoading ? (
                    <div className="rooms-loading-placeholder">
                      <span className="spinner-border spinner-border-sm" />
                      Loading rooms...
                    </div>
                  ) : (
                    <div className="rooms-beds-empty">
                      <h5>No rooms on this floor</h5>
                      <p>Add a room to get started.</p>
                    </div>
                  )
                ) : (
                  <div
                    className={`rooms-grid ${roomsLoading ? "rooms-loading" : ""}`}
                  >
                    {rooms.map((room) => {
                      const roomBeds = room.beds || [];

                      const occupiedBeds = roomBeds.filter(
                        (bed) => bed.status === "OCCUPIED",
                      ).length;

                      const reservedBeds = roomBeds.filter(
                        (bed) => bed.status === "RESERVED",
                      ).length;

                      const activeBeds = roomBeds.filter(
                        (bed) => bed.status !== "INACTIVE",
                      );

                      const occupancy = room.capacity
                        ? (occupiedBeds / room.capacity) * 100
                        : 0;

                      return (
                        <div className="room-card" key={room.id}>
                          <div className="room-card-header">
                            <div className="room-icon">
                              <FiHome />
                            </div>

                            <span className="room-status">{room.status}</span>
                          </div>

                          <h5>Room {room.room_number}</h5>

                          <p className="room-type">
                            {room.room_type?.replace(/_/g, " ")}
                          </p>

                          <div className="room-info">
                            <span>
                              <FiUsers /> {occupiedBeds}/{room.capacity}{" "}
                              Occupied
                              {reservedBeds > 0 && (
                                <small className="d-block text-primary">
                                  {reservedBeds} Reserved
                                </small>
                              )}
                            </span>

                            <strong>
                              ₹
                              {Number(room.monthly_rent || 0).toLocaleString(
                                "en-IN",
                              )}
                              <small>/month</small>
                            </strong>
                          </div>

                          <div className="room-occupancy-track">
                            <div
                              className="room-occupancy-fill"
                              style={{
                                width: `${Math.min(occupancy, 100)}%`,
                              }}
                            />
                          </div>

                          <div className="room-beds-heading">
                            <span>Beds</span>
                            <span>
                              {activeBeds.length} / {room.capacity}
                            </span>
                          </div>

                          <div className="room-bed-list">
                            {activeBeds.map((bed) => (
                              <div className="room-bed-item" key={bed.id}>
                                <span className="bed-name">
                                  Bed {bed.bed_number}
                                </span>

                                <span
                                  className={`bed-status ${getBedStatusClass(
                                    bed.status,
                                  )}`}
                                >
                                  {getBedStatusLabel(bed.status)}
                                </span>
                              </div>
                            ))}
                          </div>

                          <button
                            type="button"
                            className="room-view-details-button"
                            onClick={() => setSelectedRoom(room)}
                          >
                            View Details
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}
        </>
      )}
      {showAddRoom && (
        <AddRoomModal
          propertyId={propertyId}
          onClose={() => setShowAddRoom(false)}
          onSuccess={(createdRoom) => {
            setShowAddRoom(false);

            setSelectedFloor(createdRoom.floor?.trim() || "Unassigned");

            setRefreshKey((previous) => previous + 1);
          }}
        />
      )}

      {/* Room Details Modal */}
      {selectedRoom && !showEditRoom && (
        <RoomDetailsModal
          room={selectedRoom}
          onClose={() => setSelectedRoom(null)}
          onEdit={() => setShowEditRoom(true)}
          onAddBed={() => handleAddBed(selectedRoom)}
          onReactivateBed={handleReactivateBed}
          bedLoading={reactivatingBed}
          onEditBed={(bed) => {
            setSelectedBed(bed);
            setShowEditBed(true);
          }}
        />
      )}

      {/* Edit Room Modal */}
      {selectedRoom && showEditRoom && (
        <EditRoomModal
          room={selectedRoom}
          onClose={() => setShowEditRoom(false)}
          onSuccess={() => {
            setShowEditRoom(false);
            setSelectedRoom(null);
            setRefreshKey((previous) => previous + 1);
          }}
        />
      )}

      {/* Edit Bed Modal */}
      {selectedBed && showEditBed && (
        <EditBedModal
          bed={selectedBed}
          onClose={() => {
            setShowEditBed(false);
            setSelectedBed(null);
          }}
          onSuccess={() => {
            setShowEditBed(false);
            setSelectedBed(null);
            setSelectedRoom(null);
            setRefreshKey((previous) => previous + 1);
          }}
        />
      )}

      {/* Reactivate Bed Confirmation Modal */}
      {bedToReactivate && (
        <div
          className="room-modal-overlay"
          onClick={() => {
            if (!reactivatingBed) {
              setBedToReactivate(null);
              setReactivateError("");
            }
          }}
        >
          <div
            className="room-modal reactivate-confirm-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="room-modal-header">
              <div>
                <h4>Reactivate Bed?</h4>
                <p>Confirm bed availability</p>
              </div>

              <button
                type="button"
                className="room-modal-close"
                disabled={reactivatingBed}
                onClick={() => {
                  setBedToReactivate(null);
                  setReactivateError("");
                }}
              >
                ×
              </button>
            </div>

            <div className="room-modal-body">
              <div className="reactivate-confirm-icon">
                <FiHome />
              </div>

              <h5>Reactivate Bed {bedToReactivate.bed_number}?</h5>

              <p>
                This bed will become available for a new resident. Are you sure
                you want to continue?
              </p>

              {reactivateError && (
                <div className="alert alert-danger">{reactivateError}</div>
              )}
            </div>

            <div className="room-modal-footer">
              <button
                type="button"
                className="room-cancel-button"
                disabled={reactivatingBed}
                onClick={() => {
                  setBedToReactivate(null);
                  setReactivateError("");
                }}
              >
                Cancel
              </button>

              <button
                type="button"
                className="room-save-button"
                disabled={reactivatingBed}
                onClick={confirmReactivateBed}
              >
                {reactivatingBed ? "Reactivating..." : "Yes, Reactivate"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default RoomsBeds;
