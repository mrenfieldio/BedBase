
import { useEffect, useState } from "react";
import { FiX, FiCalendar, FiSettings } from "react-icons/fi";
import { updatePropertyBillingSettings } from "../../services/propertyService";

function BillingSettingsModal({ propertyId, settings, onClose, onUpdated }) {
  const [formData, setFormData] = useState({
    rent_due_day: "",
    default_notice_days: "",
  });

  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setFormData({
      rent_due_day: settings?.rent_due_day ?? "",
      default_notice_days: settings?.default_notice_days ?? "",
    });
  }, [settings]);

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

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrors({});

    const rentDay = Number(formData.rent_due_day);
    const noticeDays = Number(formData.default_notice_days);

    if (!Number.isInteger(rentDay) || rentDay < 1 || rentDay > 28) {
      setErrors({
        rent_due_day: "Choose a rent due day between 1 and 28.",
      });
      return;
    }

    if (
      formData.default_notice_days !== "" &&
      (!Number.isInteger(noticeDays) || noticeDays < 1 || noticeDays > 365)
    ) {
      setErrors({
        default_notice_days: "Notice period must be between 1 and 365 days.",
      });
      return;
    }

    setSubmitting(true);

    try {
      const updatedSettings = await updatePropertyBillingSettings(
        propertyId,
        {
          rent_due_day: rentDay,
          default_notice_days:
            formData.default_notice_days === "" ? null : noticeDays,
        }
      );

      await onUpdated(updatedSettings);
      onClose();
    } catch (error) {
      const responseData = error.response?.data;

      if (responseData && typeof responseData === "object") {
        setErrors(responseData);
      } else {
        setErrors({
          detail: "Unable to update billing settings. Please try again.",
        });
      }
    } finally {
      setSubmitting(false);
    }
  };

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
        aria-labelledby="billing-modal-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="property-modal-header">
          <div className="property-modal-heading">
            <div className="property-modal-icon">
              <FiSettings />
            </div>

            <div>
              <h2 id="billing-modal-title">Billing configuration</h2>
              <p>Configure rent collection and notice period settings.</p>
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

              <div className="property-form-group property-form-full">
                <label htmlFor="rent_due_day">
                  Monthly rent due day <span>*</span>
                </label>

                <select
                  id="rent_due_day"
                  name="rent_due_day"
                  value={formData.rent_due_day}
                  onChange={handleChange}
                  required
                  disabled={submitting}
                >
                  <option value="">Select due day</option>

                  {Array.from({ length: 28 }, (_, index) => index + 1).map(
                    (day) => (
                      <option key={day} value={day}>
                        {day}{day === 1 ? "st" : day === 2 ? "nd" : day === 3 ? "rd" : "th"} of every month
                      </option>
                    )
                  )}
                </select>

                {getFieldError("rent_due_day") && (
                  <small className="property-field-error">
                    {getFieldError("rent_due_day")}
                  </small>
                )}

                <small className="billing-field-help">
                  Choose a day between 1 and 28. This avoids month-end
                  date ambiguity.
                </small>
              </div>

              <div className="property-form-group property-form-full">
                <label htmlFor="default_notice_days">
                  Default notice period (days)
                </label>

                <input
                  id="default_notice_days"
                  name="default_notice_days"
                  type="number"
                  min="1"
                  max="365"
                  value={formData.default_notice_days}
                  onChange={handleChange}
                  placeholder="e.g. 30"
                  disabled={submitting}
                />

                {getFieldError("default_notice_days") && (
                  <small className="property-field-error">
                    {getFieldError("default_notice_days")}
                  </small>
                )}

                <small className="billing-field-help">
                  This is the default notice period for new resident stays.
                  Existing stays retain their saved terms.
                </small>
              </div>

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
              {submitting ? "Saving..." : "Save configuration"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default BillingSettingsModal;
