
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FiPlus, FiUsers, FiHome } from "react-icons/fi";

import {
  getFloorSummary,
  getRoomsByFloor,
} from "../../services/roomService";

import "./rooms-beds.css";

function RoomsBeds() {
  const [searchParams] = useSearchParams();
  const propertyId = searchParams.get("property_id");

  const [floorData, setFloorData] = useState(null);
  const [rooms, setRooms] = useState([]);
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
        setSelectedFloor(data.floors?.[0]?.floor || "");
      } catch (err) {
        console.error("Unable to fetch floor summary:", err);
        setError("Unable to load floor information.");
        setFloorData(null);
      } finally {
        setLoading(false);
      }
    };

    fetchFloorSummary();
  }, [propertyId]);

  useEffect(() => {
    if (!propertyId || !selectedFloor) {
      setRooms([]);
      return;
    }

    const fetchRooms = async () => {
      try {
        setRoomsLoading(true);
        setError("");

        const data = await getRoomsByFloor(propertyId, selectedFloor);
        setRooms(data);
      } catch (err) {
        console.error("Unable to fetch rooms:", err);
        setError("Unable to load rooms.");
        setRooms([]);
      } finally {
        setRoomsLoading(false);
      }
    };

    fetchRooms();
  }, [propertyId, selectedFloor]);

  const currentFloor = floorData?.floors?.find(
    (floor) => floor.floor === selectedFloor
  );

  const getBedStatusClass = (status) => {
    switch (status) {
      case "OCCUPIED":
        return "occupied";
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
      case "AVAILABLE":
        return "Available";
      case "MAINTENANCE":
        return "Maintenance";
      default:
        return status;
    }
  };

  return (
    <div className="rooms-beds-page">
      <div className="rooms-beds-header">
        <div>
          <h2>Rooms & Beds</h2>
          <p>
            Manage rooms, bed availability and occupancy across your properties.
          </p>
        </div>

        {propertyId && (
          <button className="rooms-add-button" disabled>
            <FiPlus /> Add Room
          </button>
        )}
      </div>

      {!propertyId && (
        <div className="rooms-beds-empty">
          <h5>Select a property</h5>
          <p>
            Choose an individual property from the navbar to manage its rooms and beds.
          </p>
        </div>
      )}

      {loading && <p>Loading floor information...</p>}

      {error && <div className="alert alert-danger">{error}</div>}

      {propertyId && !loading && floorData && (
        <>
          <div className="rooms-beds-property-heading">
            <h4>{floorData.property.name}</h4>
          </div>

          {floorData.floors.length === 0 ? (
            <div className="rooms-beds-empty">
              <h5>No floors or rooms found</h5>
              <p>Add your first room to start managing beds.</p>
            </div>
          ) : (
            <>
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

              {currentFloor && (
                <div className="rooms-beds-summary">
                  <div>
                    <span>Total Rooms</span>
                    <strong>{currentFloor.total_rooms}</strong>
                  </div>
                  <div>
                    <span>Total Beds</span>
                    <strong>{currentFloor.total_beds}</strong>
                  </div>
                  <div>
                    <span>Occupied Beds</span>
                    <strong>{currentFloor.occupied_beds}</strong>
                  </div>
                  <div>
                    <span>Available Beds</span>
                    <strong>{currentFloor.available_beds}</strong>
                  </div>
                  <div>
                    <span>Maintenance Beds</span>
                    <strong>{currentFloor.maintenance_beds}</strong>
                  </div>
                </div>
              )}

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

              {roomsLoading ? (
                <p>Loading rooms...</p>
              ) : rooms.length === 0 ? (
                <div className="rooms-beds-empty">
                  <h5>No rooms on this floor</h5>
                  <p>Add a room to get started.</p>
                </div>
              ) : (
                <div className="rooms-grid">
                  {rooms.map((room) => {
                    const occupiedBeds = room.beds.filter(
                      (bed) => bed.status === "OCCUPIED"
                    ).length;

                    const activeBeds = room.beds.filter(
                      (bed) => bed.status !== "INACTIVE"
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

                          <span className="room-status">
                            {room.status}
                          </span>
                        </div>

                        <h5>Room {room.room_number}</h5>

                        <p className="room-type">
                          {room.room_type.replace("_", " ")}
                        </p>

                        <div className="room-info">
                          <span>
                            <FiUsers /> {occupiedBeds}/{room.capacity} Occupied
                          </span>
                          <strong>
                            ₹{Number(room.monthly_rent).toLocaleString("en-IN")}
                            <small>/month</small>
                          </strong>
                        </div>

                        <div className="room-occupancy-track">
                          <div
                            className="room-occupancy-fill"
                            style={{ width: `${Math.min(occupancy, 100)}%` }}
                          />
                        </div>

                        <div className="room-beds-heading">
                          <span>Beds</span>
                          <span>{activeBeds.length} / {room.capacity}</span>
                        </div>

                        <div className="room-bed-list">
                          {activeBeds.map((bed) => (
                            <div className="room-bed-item" key={bed.id}>
                              <span className="bed-name">
                                Bed {bed.bed_number}
                              </span>

                              <span
                                className={`bed-status ${getBedStatusClass(
                                  bed.status
                                )}`}
                              >
                                {getBedStatusLabel(bed.status)}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}

export default RoomsBeds;
