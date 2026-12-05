
import { useEffect, useState } from "react";
import { FiX, FiEdit } from "react-icons/fi";
import { updateProperty } from "../../services/propertyService";

function EditPropertyModal({ property, onClose, onUpdated }) {
  const [formData, setFormData] = useState({
    name: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
    contact_number: "",
  });

  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (property) {
      setFormData({
        name: property.name || "",
        address: property.address || "",
        city: property.city || "",
        state: property.state || "",
        pincode: property.pincode || "",
        contact_number: property.contact_number || "",
      });
    }
  }, [property]);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));

    setErrors((previous) => ({
      ...previous,
      [name]: "",
      detail: "",
    }));
  };

  const getFieldError = (name) => {
    const value = errors[name];
    if (!value) return "";

    return Array.isArray(value) ? value.join(" ") : String(value);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrors({});
    setSubmitting(true);

    try {
      const updatedProperty = await updateProperty(
        property.id,
        formData
      );

      await onUpdated(updatedProperty);
      onClose();
    } catch (error) {
      const responseData = error.response?.data;

      if (responseData && typeof responseData === "object") {
        setErrors(responseData);
      } else {
        setErrors({
          detail: "Unable to update property. Please try again.",
        });
      }
    } finally {
      setSubmitting(false);
    }
  };

  const fields = [
    { name: "name", label: "Property name", full: true },
    { name: "address", label: "Complete address", full: true },
    { name: "city", label: "City" },
    { name: "state", label: "State" },
    { name: "pincode", label: "Pincode" },
    { name: "contact_number", label: "Contact number" },
  ];

  return (
    <div className="property-modal-backdrop" onMouseDown={onClose}>
      <div
        className="property-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="edit-property-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="property-modal-header">
          <div className="property-modal-heading">
            <div className="property-modal-icon">
              <FiEdit />
            </div>

            <div>
              <h2 id="edit-property-title">Edit property</h2>
              <p>Update your property information.</p>
            </div>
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
        </div>

        <form onSubmit={handleSubmit}>
          <div className="property-modal-body">
            <div className="property-form-grid">
              {fields.map((field) => (
                <div
                  key={field.name}
                  className={`property-form-group ${
                    field.full ? "property-form-full" : ""
                  }`}
                >
                  <label htmlFor={`edit-${field.name}`}>
                    {field.label} <span>*</span>
                  </label>

                  <input
                    id={`edit-${field.name}`}
                    name={field.name}
                    type="text"
                    value={formData[field.name]}
                    onChange={handleChange}
                    required
                    disabled={submitting}
                    className={
                      getFieldError(field.name) ? "is-invalid" : ""
                    }
                  />

                  {getFieldError(field.name) && (
                    <small className="property-field-error">
                      {getFieldError(field.name)}
                    </small>
                  )}
                </div>
              ))}
            </div>

            {errors.detail && (
              <p className="property-form-error">{errors.detail}</p>
            )}

            {errors.non_field_errors && (
              <p className="property-form-error">
                {Array.isArray(errors.non_field_errors)
                  ? errors.non_field_errors.join(" ")
                  : errors.non_field_errors}
              </p>
            )}
          </div>

          <div className="property-modal-footer">
            <button
              type="button"
              className="property-cancel-btn"
              onClick={onClose}
              disabled={submitting}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="property-submit-btn"
              disabled={submitting}
            >
              {submitting ? "Saving..." : "Save changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default EditPropertyModal;
