import { useState } from "react";
import { FiX, FiPlus, FiMinus } from "react-icons/fi";
import { createRoom } from "../../services/roomService";

function AddRoomModal({ propertyId, onClose, onSuccess }) {
  const [formData, setFormData] = useState({
    room_number: "",
    floor: "",
    room_type: "DOUBLE",
    capacity: 2,
    monthly_rent: "",
    status: "ACTIVE",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (event) => {
    const { name, value } = event.target;

    if (name === "room_type") {
      const capacityMap = {
        SINGLE: 1,
        DOUBLE: 2,
        TRIPLE: 3,
        FOUR_SHARING: 4,
      };

      setFormData((previous) => ({
        ...previous,
        room_type: value,
        capacity: capacityMap[value],
      }));

      return;
    }

    setFormData((previous) => ({
      ...previous,
      [name]: name === "capacity" ? Number(value) : value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!formData.room_number.trim()) {
      setError("Room number is required.");
      return;
    }

    if (!Number.isInteger(formData.capacity) || formData.capacity < 1) {
      setError("Bed capacity must be at least 1.");
      return;
    }

    if (!formData.monthly_rent || Number(formData.monthly_rent) <= 0) {
      setError("Enter a valid monthly rent.");
      return;
    }

    try {
      setLoading(true);

      const createdRoom = await createRoom({
        ...formData,
        property: Number(propertyId),
        floor: formData.floor.trim(),
        room_number: formData.room_number.trim(),
      });

      onSuccess(createdRoom);
    } catch (err) {
      const responseData = err.response?.data;

      const message =
        typeof responseData === "string"
          ? responseData
          : Object.entries(responseData || {})
              .map(
                ([field, messages]) =>
                  `${field}: ${
                    Array.isArray(messages) ? messages.join(", ") : messages
                  }`,
              )
              .join("\n");

      setError(message || "Unable to create room. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="room-modal-overlay" onClick={onClose}>
      <div className="room-modal" onClick={(event) => event.stopPropagation()}>
        <div className="room-modal-header">
          <div>
            <h4>Add New Room</h4>
            <p>Enter the room details and configure its beds.</p>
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
            {error && <div className="alert alert-danger">{error}</div>}

            <div className="room-form-grid">
              <div className="room-form-group">
                <label>Room Number *</label>
                <input
                  type="text"
                  name="room_number"
                  className="form-control"
                  placeholder="e.g. 102"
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
                  placeholder="e.g. 1"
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
                  placeholder="e.g. 8000"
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
                      capacity: Math.max(1, previous.capacity - 1),
                    }))
                  }
                  disabled={formData.capacity <= 1}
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
                {formData.capacity} bed(s) will be created automatically.
              </small>
            </div>

            <div className="room-auto-beds">
              <div className="room-auto-beds-heading">
                <strong>Automatic Bed Creation</strong>
                <span>{formData.capacity} beds</span>
              </div>

              <div className="room-auto-beds-list">
                {Array.from({ length: formData.capacity }, (_, index) => (
                  <div key={index}>
                    <span>Bed {index + 1}</span>
                    <span>Available</span>
                  </div>
                ))}
              </div>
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
              {loading ? "Creating..." : "Create Room"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AddRoomModal;
