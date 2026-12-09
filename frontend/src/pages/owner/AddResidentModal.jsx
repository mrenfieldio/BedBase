import { useEffect, useState } from "react";
import { FiX, FiUserPlus } from "react-icons/fi";
import { getOwnerProperties } from "../../services/propertyService";
import { sendResidentInvitation } from "../../services/residentService";

function AddResidentModal({ selectedPropertyId, onClose, onSuccess }) {
  const [residentName, setResidentName] = useState("");
  const [properties, setProperties] = useState([]);
  const [propertyId, setPropertyId] = useState(selectedPropertyId || "");

  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [whatsappConsent, setWhatsappConsent] = useState(false);

  const [loadingProperties, setLoadingProperties] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const loadProperties = async () => {
      try {
        const data = await getOwnerProperties();
        const activeProperties = (
          Array.isArray(data) ? data : data.results || []
        ).filter((property) => property.is_active);

        setProperties(activeProperties);

        if (selectedPropertyId) {
          setPropertyId(String(selectedPropertyId));
        }
      } catch (err) {
        setError("Unable to load properties.");
      } finally {
        setLoadingProperties(false);
      }
    };

    loadProperties();
  }, [selectedPropertyId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!propertyId) {
      setError("Please select a property.");
      return;
    }
    if (!residentName.trim()) {
      setError("Resident full name is required.");
      return;
    }

    if (!email.trim()) {
      setError("Resident email is required.");
      return;
    }

    try {
      setSubmitting(true);

      await sendResidentInvitation({
        property: Number(propertyId),
        resident_name: residentName.trim(),
        email: email.trim(),
        phone: phone.trim(),
        whatsapp_consent: whatsappConsent,
      });

      onSuccess();
    } catch (err) {
      const data = err.response?.data;
      const message =
        data?.detail ||
        data?.resident_name?.[0] ||
        data?.email?.[0] ||
        data?.phone?.[0] ||
        data?.property?.[0] ||
        "Unable to send resident invitation.";

      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="resident-modal-overlay">
      <div className="resident-modal">
        <div className="resident-modal-header">
          <div>
            <div className="resident-modal-icon">
              <FiUserPlus />
            </div>
            <h4>Invite Resident</h4>
            <p>Send an invitation to join your PG.</p>
          </div>

          <button type="button" onClick={onClose}>
            <FiX />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          {error && <div className="alert alert-danger py-2">{error}</div>}

          <div className="mb-3">
            <label className="form-label">Property *</label>

            <select
              className="form-select"
              value={propertyId}
              onChange={(e) => setPropertyId(e.target.value)}
              disabled={loadingProperties || Boolean(selectedPropertyId)}
              required
            >
              <option value="">
                {loadingProperties
                  ? "Loading properties..."
                  : "Select property"}
              </option>

              {properties.map((property) => (
                <option key={property.id} value={property.id}>
                  {property.name}
                </option>
              ))}
            </select>
          </div>

          <div className="mb-3">
            <label className="form-label">Full name *</label>
            <input
              type="text"
              className="form-control"
              placeholder="Enter resident's full name"
              value={residentName}
              onChange={(e) => setResidentName(e.target.value)}
              maxLength={150}
              required
            />
          </div>

          <div className="mb-3">
            <label className="form-label">Email address *</label>
            <input
              type="email"
              className="form-control"
              placeholder="resident@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="mb-3">
            <label className="form-label">Phone number</label>
            <input
              type="tel"
              className="form-control"
              placeholder="+91 9876543210"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
            />
          </div>

          <div className="form-check mb-4">
            <input
              type="checkbox"
              className="form-check-input"
              id="residentWhatsappConsent"
              checked={whatsappConsent}
              onChange={(e) => setWhatsappConsent(e.target.checked)}
            />

            <label
              className="form-check-label"
              htmlFor="residentWhatsappConsent"
            >
              Resident has consented to receive WhatsApp messages.
            </label>
          </div>

          <div className="resident-modal-actions">
            <button
              type="button"
              className="btn btn-light"
              onClick={onClose}
              disabled={submitting}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting || loadingProperties}
            >
              {submitting ? "Sending..." : "Send Invitation"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AddResidentModal;
