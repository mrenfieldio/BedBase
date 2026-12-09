
import { useState } from "react";
import { FiX, FiPlus, FiMinus } from "react-icons/fi";
import { updateRoom } from "../../services/roomService";

function EditRoomModal({ room, onClose, onSuccess }) {
  const [formData, setFormData] = useState({
    room_number: room.room_number || "",
    floor: room.floor || "",
    room_type: room.room_type,
    capacity: room.capacity,
    monthly_rent: room.monthly_rent,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const existingBeds = room.beds?.length || 0;

  const handleChange = (event) => {
    const { name, value } = event.target;

    if (name === "room_type") {
      const capacityMap = {
        SINGLE: 1,
        DOUBLE: 2,
        TRIPLE: 3,
        FOUR_SHARING: 4,
      };

      const suggestedCapacity = capacityMap[value];

      setFormData((previous) => ({
        ...previous,
        room_type: value,
        capacity: Math.max(suggestedCapacity, existingBeds),
      }));

      return;
    }

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!formData.room_number.trim()) {
      setError("Room number is required.");
      return;
    }

    if (!Number.isInteger(Number(formData.capacity)) ||
        Number(formData.capacity) < existingBeds ||
        Number(formData.capacity) < 1) {
      setError(
        `Capacity cannot be less than the ${existingBeds} existing beds.`
      );
      return;
    }

    if (!formData.monthly_rent || Number(formData.monthly_rent) <= 0) {
      setError("Enter a valid monthly rent.");
      return;
    }

    try {
      setLoading(true);

      const updatedRoom = await updateRoom(room.id, {
        room_number: formData.room_number.trim(),
        floor: formData.floor.trim(),
        room_type: formData.room_type,
        capacity: Number(formData.capacity),
        monthly_rent: formData.monthly_rent,
      });

      onSuccess(updatedRoom);
    } catch (err) {
      const responseData = err.response?.data;

      const message =
        typeof responseData === "string"
          ? responseData
          : Object.entries(responseData || {})
              .map(([field, messages]) =>
                `${field}: ${
                  Array.isArray(messages)
                    ? messages.join(", ")
                    : typeof messages === "object"
                      ? JSON.stringify(messages)
                      : messages
                }`
              )
              .join("\n");

      setError(message || "Unable to update room. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="room-modal-overlay" onClick={onClose}>
      <div
        className="room-modal"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="room-modal-header">
          <div>
            <h4>Edit Room {room.room_number}</h4>
            <p>Update room information and configuration.</p>
          </div>

          <button
            type="button"
            className="room-modal-close"
            onClick={onClose}
            aria-label="Close modal"
          >
            <FiX />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="room-modal-body">
            {error && (
              <div className="alert alert-danger" role="alert">
                {error}
              </div>
            )}

            <div className="room-form-grid">
              <div className="room-form-group">
                <label>Room Number *</label>
                <input
                  type="text"
                  name="room_number"
                  className="form-control"
                  value={formData.room_number}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="room-form-group">
                <label>Floor</label>
                <input
                  type="text"
                  name="floor"
                  className="form-control"
                  value={formData.floor}
                  onChange={handleChange}
                />
              </div>

              <div className="room-form-group">
                <label>Room Type *</label>
                <select
                  name="room_type"
                  className="form-select"
                  value={formData.room_type}
                  onChange={handleChange}
                >
                  <option value="SINGLE">Single Sharing</option>
                  <option value="DOUBLE">Double Sharing</option>
                  <option value="TRIPLE">Triple Sharing</option>
                  <option value="FOUR_SHARING">Four Sharing</option>
                </select>
              </div>

              <div className="room-form-group">
                <label>Monthly Rent (₹) *</label>
                <input
                  type="number"
                  name="monthly_rent"
                  className="form-control"
                  min="0.01"
                  step="0.01"
                  value={formData.monthly_rent}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            <div className="room-form-group room-capacity-group">
              <label>Bed Capacity *</label>

              <div className="capacity-control">
                <button
                  type="button"
                  onClick={() =>
                    setFormData((previous) => ({
                      ...previous,
                      capacity: Math.max(
                        existingBeds,
                        previous.capacity - 1
                      ),
                    }))
                  }
                  disabled={formData.capacity <= existingBeds}
                >
                  <FiMinus />
                </button>

                <strong>{formData.capacity}</strong>

                <button
                  type="button"
                  onClick={() =>
                    setFormData((previous) => ({
                      ...previous,
                      capacity: Math.min(50, previous.capacity + 1),
                    }))
                  }
                  disabled={formData.capacity >= 50}
                >
                  <FiPlus />
                </button>
              </div>

              <small>
                Existing beds: {existingBeds}. Capacity cannot be lower
                than the existing bed count.
              </small>
            </div>
          </div>

          <div className="room-modal-footer">
            <button
              type="button"
              className="room-cancel-button"
              onClick={onClose}
              disabled={loading}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="room-save-button"
              disabled={loading}
            >
              {loading ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default EditRoomModal;
