
import { useState } from "react";
import { FiX } from "react-icons/fi";
import { updateBed } from "../../services/roomService";

function EditBedModal({ bed, onClose, onSuccess }) {
  const [bedNumber, setBedNumber] = useState(bed.bed_number || "");
  const [status, setStatus] = useState(bed.status || "AVAILABLE");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const statusOptions = {
    AVAILABLE: ["AVAILABLE", "MAINTENANCE", "INACTIVE"],
    MAINTENANCE: ["AVAILABLE", "MAINTENANCE", "INACTIVE"],
  };

  const allowedStatuses = statusOptions[bed.status] || [];

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    const trimmedNumber = bedNumber.trim();

    if (!trimmedNumber) {
      setError("Bed number is required.");
      return;
    }

    try {
      setLoading(true);

      const updatedBed = await updateBed(bed.id, {
        bed_number: trimmedNumber,
        status,
      });

      onSuccess(updatedBed);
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
                  }`
              )
              .join(", ");

      setError(message || "Unable to update bed.");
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
            <h4>Edit Bed</h4>
            <p>Update bed information.</p>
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
              <div className="alert alert-danger">{error}</div>
            )}

            <div className="room-form-group">
              <label>Bed Number *</label>
              <input
                type="text"
                className="form-control"
                value={bedNumber}
                onChange={(event) => setBedNumber(event.target.value)}
                required
                disabled={loading || bed.status === "INACTIVE"}
              />
            </div>

            <div className="room-form-group">
              <label>Bed Status</label>
              <select
                className="form-select"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
                disabled={loading || allowedStatuses.length === 0}
              >
                {allowedStatuses.map((option) => (
                  <option key={option} value={option}>
                    {option.replace("_", " ")}
                  </option>
                ))}
                {allowedStatuses.length === 0 && (
                  <option value={bed.status}>{bed.status}</option>
                )}
              </select>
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
              disabled={loading || bed.status === "INACTIVE"}
            >
              {loading ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default EditBedModal;
