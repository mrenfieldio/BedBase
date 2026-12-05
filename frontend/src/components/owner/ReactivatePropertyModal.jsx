
import { useState } from "react";
import { FiCheckCircle, FiX } from "react-icons/fi";
import { reactivateProperty } from "../../services/propertyService";

function ReactivatePropertyModal({
  property,
  onClose,
  onReactivated,
}) {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleReactivate = async () => {
    setSubmitting(true);
    setError("");

    try {
      await reactivateProperty(property.id);
      await onReactivated();
      onClose();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to reactivate property. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="property-modal-backdrop" onMouseDown={onClose}>
      <div
        className="property-confirm-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="reactivate-property-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="property-reactivate-icon">
          <FiCheckCircle />
        </div>

        <button
          type="button"
          className="property-modal-close"
          onClick={onClose}
          disabled={submitting}
          aria-label="Close"
        >
          <FiX />
        </button>

        <h2 id="reactivate-property-title">
          Reactivate {property.name}?
        </h2>

        <p>
          This property will become active again and will be available
          for normal property management operations.
        </p>

        {error && (
          <p className="property-form-error" role="alert">
            {error}
          </p>
        )}

        <div className="property-confirm-actions">
          <button
            type="button"
            className="property-cancel-btn"
            onClick={onClose}
            disabled={submitting}
          >
            Cancel
          </button>

          <button
            type="button"
            className="property-reactivate-btn"
            onClick={handleReactivate}
            disabled={submitting}
          >
            {submitting ? "Reactivating..." : "Reactivate property"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ReactivatePropertyModal;
