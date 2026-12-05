
import { useState } from "react";
import { FiX, FiHome } from "react-icons/fi";
import { createProperty } from "../../services/propertyService";

const initialForm = {
  name: "",
  address: "",
  city: "",
  state: "",
  pincode: "",
  contact_number: "",
};

function AddPropertyModal({ onClose, onCreated }) {
  const [formData, setFormData] = useState(initialForm);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));

    setErrors((previous) => ({
      ...previous,
      [name]: "",
      non_field_errors: "",
      detail: "",
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrors({});
    setSubmitting(true);

    try {
      const property = await createProperty(formData);
      onCreated(property);
      onClose();
    } catch (error) {
      const responseData = error.response?.data;

      if (responseData && typeof responseData === "object") {
        setErrors(responseData);
      } else {
        setErrors({
          detail: "Unable to create property. Please try again.",
        });
      }
    } finally {
      setSubmitting(false);
    }
  };

  const fields = [
    { name: "name", label: "Property name", placeholder: "e.g. Sunrise PG", required: true },
    { name: "address", label: "Address", placeholder: "Enter complete address", required: true },
    { name: "city", label: "City", placeholder: "Enter city", required: true },
    { name: "state", label: "State", placeholder: "Enter state", required: true },
    { name: "pincode", label: "Pincode", placeholder: "Enter pincode", required: true },
    { name: "contact_number", label: "Contact number", placeholder: "Enter contact number", required: true },
  ];

  const getFieldError = (name) => {
    const value = errors[name];
    if (!value) return "";
    return Array.isArray(value) ? value.join(" ") : String(value);
  };

  return (
    <div className="property-modal-backdrop" onMouseDown={onClose}>
      <div
        className="property-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="add-property-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="property-modal-header">
          <div className="property-modal-heading">
            <div className="property-modal-icon">
              <FiHome />
            </div>
            <div>
              <h2 id="add-property-title">Add new property</h2>
              <p>Enter the details of your PG or hostel.</p>
            </div>
          </div>

          <button
            type="button"
            className="property-modal-close"
            onClick={onClose}
            aria-label="Close"
            disabled={submitting}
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
                    field.name === "name" || field.name === "address"
                      ? "property-form-full"
                      : ""
                  }`}
                >
                  <label htmlFor={field.name}>
                    {field.label}
                    {field.required && <span> *</span>}
                  </label>

                  <input
                    id={field.name}
                    name={field.name}
                    type="text"
                    value={formData[field.name]}
                    onChange={handleChange}
                    placeholder={field.placeholder}
                    required={field.required}
                    disabled={submitting}
                    className={getFieldError(field.name) ? "is-invalid" : ""}
                  />

                  {getFieldError(field.name) && (
                    <small className="property-field-error">
                      {getFieldError(field.name)}
                    </small>
                  )}
                </div>
              ))}
            </div>

            {(errors.detail || errors.non_field_errors) && (
              <p className="property-form-error">
                {errors.detail ||
                  (Array.isArray(errors.non_field_errors)
                    ? errors.non_field_errors.join(" ")
                    : errors.non_field_errors)}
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
              {submitting ? "Creating..." : "Create property"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AddPropertyModal;
