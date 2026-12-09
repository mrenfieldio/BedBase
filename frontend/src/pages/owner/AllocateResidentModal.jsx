
import { useEffect, useState } from "react";
import { FiX } from "react-icons/fi";

import { getOwnerProperties } from "../../services/propertyService";
import {
  getFloorSummary,
  getRoomsByFloor,
} from "../../services/roomService";
import { allocateResidentBed } from "../../services/stayService";

function AllocateResidentModal({
  resident,
  selectedPropertyId,
  onClose,
  onSuccess,
}) {
  const [properties, setProperties] = useState([]);
  const [floors, setFloors] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [beds, setBeds] = useState([]);

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [formData, setFormData] = useState({
    property: selectedPropertyId || "",
    floor: "",
    room: "",
    bed: "",
    move_in_date: "",
    expected_move_out_date: "",
    monthly_rent: "",
  });

  // Load owner's properties when no property is selected
  useEffect(() => {
    const loadProperties = async () => {
      try {
        const data = await getOwnerProperties();
        setProperties(Array.isArray(data) ? data : data.results || []);
      } catch (err) {
        setError("Unable to load properties.");
      }
    };

    if (!selectedPropertyId) {
      loadProperties();
    }
  }, [selectedPropertyId]);

  // Load floors whenever property changes
  useEffect(() => {
    if (!formData.property) {
      setFloors([]);
      setRooms([]);
      setBeds([]);
      return;
    }

    const loadFloors = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await getFloorSummary(formData.property);
        setFloors(data.floors || []);

        setFormData((previous) => ({
          ...previous,
          floor: "",
          room: "",
          bed: "",
          monthly_rent: "",
        }));

        setRooms([]);
        setBeds([]);
      } catch (err) {
        setError("Unable to load floors for this property.");
      } finally {
        setLoading(false);
      }
    };

    loadFloors();
  }, [formData.property]);

  // Load rooms whenever floor changes
  useEffect(() => {
    if (!formData.property || !formData.floor) {
      setRooms([]);
      setBeds([]);
      return;
    }

    const loadRooms = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await getRoomsByFloor(
          formData.property,
          formData.floor,
        );

        setRooms(Array.isArray(data) ? data : []);
        setBeds([]);

        setFormData((previous) => ({
          ...previous,
          room: "",
          bed: "",
          monthly_rent: "",
        }));
      } catch (err) {
        setError("Unable to load rooms.");
      } finally {
        setLoading(false);
      }
    };

    loadRooms();
  }, [formData.property, formData.floor]);

  // Update available beds when room changes
  useEffect(() => {
    if (!formData.room) {
      setBeds([]);
      return;
    }

    const selectedRoom = rooms.find(
      (room) => String(room.id) === String(formData.room),
    );

    const availableBeds = selectedRoom?.beds?.filter(
      (bed) => bed.status === "AVAILABLE",
    ) || [];

    setBeds(availableBeds);

    setFormData((previous) => ({
      ...previous,
      bed: "",
      monthly_rent: selectedRoom?.monthly_rent || "",
    }));
  }, [formData.room, rooms]);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (
      !formData.property ||
      !formData.room ||
      !formData.bed ||
      !formData.move_in_date ||
      !formData.monthly_rent
    ) {
      setError("Please complete all required fields.");
      return;
    }

    if (
      formData.expected_move_out_date &&
      formData.expected_move_out_date < formData.move_in_date
    ) {
      setError("Expected move-out date cannot be before move-in date.");
      return;
    }

    try {
      setSaving(true);

      await allocateResidentBed({
        resident: resident.id,
        property: Number(formData.property),
        bed: Number(formData.bed),
        move_in_date: formData.move_in_date,
        expected_move_out_date:
          formData.expected_move_out_date || null,
        monthly_rent: formData.monthly_rent,
      });

      onSuccess();
    } catch (err) {
      const responseData = err.response?.data;

      const message =
        responseData?.detail ||
        responseData?.bed?.[0] ||
        responseData?.non_field_errors?.[0] ||
        "Unable to allocate this bed. Please try again.";

      setError(message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="room-modal-overlay">
      <div className="room-modal">
        <div className="room-modal-header">
          <div>
            <h4>Allocate Resident</h4>
            <p>
              Assign a room and bed to {resident.full_name}.
            </p>
          </div>

          <button
            type="button"
            className="room-modal-close"
            onClick={onClose}
          >
            <FiX />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="room-modal-body">
            {error && (
              <div className="alert alert-danger py-2">
                {error}
              </div>
            )}

            <div className="room-form-grid">
              {!selectedPropertyId && (
                <div className="room-form-group">
                  <label>Property *</label>
                  <select
                    className="form-select"
                    name="property"
                    value={formData.property}
                    onChange={handleChange}
                    required
                  >
                    <option value="">Select property</option>
                    {properties.map((property) => (
                      <option key={property.id} value={property.id}>
                        {property.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="room-form-group">
                <label>Floor *</label>
                <select
                  className="form-select"
                  name="floor"
                  value={formData.floor}
                  onChange={handleChange}
                  disabled={!floors.length || loading}
                  required
                >
                  <option value="">Select floor</option>
                  {floors.map((floor) => (
                    <option key={floor.floor} value={floor.floor}>
                      {floor.floor === "Unassigned"
                        ? "Unassigned"
                        : `Floor ${floor.floor}`}
                    </option>
                  ))}
                </select>
              </div>

              <div className="room-form-group">
                <label>Room *</label>
                <select
                  className="form-select"
                  name="room"
                  value={formData.room}
                  onChange={handleChange}
                  disabled={!rooms.length || loading}
                  required
                >
                  <option value="">Select room</option>
                  {rooms.map((room) => (
                    <option key={room.id} value={room.id}>
                      Room {room.room_number}
                    </option>
                  ))}
                </select>
              </div>

              <div className="room-form-group">
                <label>Available Bed *</label>
                <select
                  className="form-select"
                  name="bed"
                  value={formData.bed}
                  onChange={handleChange}
                  disabled={!beds.length}
                  required
                >
                  <option value="">Select bed</option>
                  {beds.map((bed) => (
                    <option key={bed.id} value={bed.id}>
                      Bed {bed.bed_number}
                    </option>
                  ))}
                </select>
                {formData.room && beds.length === 0 && (
                  <small className="text-danger">
                    No available beds in this room.
                  </small>
                )}
              </div>

              <div className="room-form-group">
                <label>Move-in Date *</label>
                <input
                  type="date"
                  className="form-control"
                  name="move_in_date"
                  value={formData.move_in_date}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="room-form-group">
                <label>Expected Move-out Date</label>
                <input
                  type="date"
                  className="form-control"
                  name="expected_move_out_date"
                  value={formData.expected_move_out_date}
                  onChange={handleChange}
                />
              </div>

              <div className="room-form-group">
                <label>Monthly Rent (₹) *</label>
                <input
                  type="number"
                  className="form-control"
                  name="monthly_rent"
                  value={formData.monthly_rent}
                  onChange={handleChange}
                  min="0.01"
                  step="0.01"
                  required
                />
              </div>
            </div>

            {loading && (
              <p className="text-muted mt-3 mb-0">
                Loading property information...
              </p>
            )}
          </div>

          <div className="room-modal-footer">
            <button
              type="button"
              className="room-cancel-button"
              onClick={onClose}
              disabled={saving}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="room-save-button"
              disabled={saving || loading}
            >
              {saving ? "Allocating..." : "Allocate Bed"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AllocateResidentModal;
