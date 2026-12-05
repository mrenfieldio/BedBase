
import { useState } from "react";
import { FiAlertTriangle, FiX } from "react-icons/fi";
import { deactivateProperty } from "../../services/propertyService";

function DeactivatePropertyModal({
  property,
  onClose,
  onDeactivated,
}) {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleDeactivate = async () => {
    setSubmitting(true);
    setError("");

    try {
      await deactivateProperty(property.id);
      await onDeactivated();
      onClose();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to deactivate property. Please try again."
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
        aria-labelledby="deactivate-property-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="property-confirm-icon">
          <FiAlertTriangle />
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

        <h2 id="deactivate-property-title">
          Deactivate {property.name}?
        </h2>

        <p>
          This property will no longer be available for normal operations.
          Its historical residents, stays, invoices and payment records
          will be preserved.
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
            className="property-deactivate-btn"
            onClick={handleDeactivate}
            disabled={submitting}
          >
            {submitting ? "Deactivating..." : "Deactivate property"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default DeactivatePropertyModal;
