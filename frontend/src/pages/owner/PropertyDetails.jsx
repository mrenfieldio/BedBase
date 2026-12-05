import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  FiArrowLeft,
  FiMapPin,
  FiPhone,
  FiCalendar,
  FiEdit,
  FiSettings,
  FiHome,
  FiRefreshCw,
} from "react-icons/fi";
import EditPropertyModal from "../../components/owner/EditPropertyModal";
import {
  getPropertyById,
  getPropertyBillingSettings,
} from "../../services/propertyService";
import BillingSettingsModal from "../../components/owner/BillingSettingsModal";
import DeactivatePropertyModal from "../../components/owner/DeactivatePropertyModal";

import "./properties.css";

function PropertyDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [showBillingModal, setShowBillingModal] = useState(false);
  const [property, setProperty] = useState(null);
  const [billingSettings, setBillingSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showEditModal, setShowEditModal] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [showDeactivateModal, setShowDeactivateModal] = useState(false);

  useEffect(() => {
    let isActive = true;

    const fetchPropertyDetails = async () => {
      try {
        setLoading(true);
        setError("");

        const [propertyData, billingData] = await Promise.all([
          getPropertyById(id),
          getPropertyBillingSettings(id),
        ]);

        if (isActive) {
          setProperty(propertyData);
          setBillingSettings(billingData);
        }
      } catch (err) {
        console.error("Property details error:", err);

        if (isActive) {
          setError(
            err.response?.data?.detail || "Unable to load property details.",
          );
        }
      } finally {
        if (isActive) {
          setLoading(false);
        }
      }
    };

    fetchPropertyDetails();

    return () => {
      isActive = false;
    };
  }, [id]);

  const handlePropertyUpdated = async () => {
    const updatedProperty = await getPropertyById(id);
    setProperty(updatedProperty);

    setSuccessMessage("Property updated successfully.");

    setTimeout(() => {
      setSuccessMessage("");
    }, 4000);
  };

  const handleBillingUpdated = (updatedSettings) => {
    setBillingSettings(updatedSettings);

    setSuccessMessage("Billing configuration updated successfully.");

    setTimeout(() => {
      setSuccessMessage("");
    }, 4000);
  };

  const handlePropertyDeactivated = () => {
    navigate("/owner/properties", {
      replace: true,
      state: {
        message: `${property.name} was deactivated successfully.`,
      },
    });
  };

  if (loading) {
    return (
      <div className="properties-loading">
        <FiRefreshCw className="loading-icon" />
        <span>Loading property details...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="property-details-error">
        <p>{error}</p>
        <button onClick={() => navigate("/owner/properties")}>
          Back to properties
        </button>
      </div>
    );
  }

  if (!property) return null;

  return (
    <div className="property-details-page">
      {/* Page navigation */}
      <button
        className="property-back-button"
        onClick={() => navigate("/owner/properties")}
      >
        <FiArrowLeft />
        Back to properties
      </button>

      {/* Property heading */}
      <div className="property-details-header">
        <div className="property-details-title">
          <div className="property-details-icon">
            <FiHome />
          </div>

          <div>
            <span className="properties-eyebrow">PROPERTY DETAILS</span>

            <h2>{property.name}</h2>

            <p>Property #{property.id}</p>
          </div>
        </div>

        <span
          className={
            property.is_active
              ? "property-status-badge active"
              : "property-status-badge inactive"
          }
        >
          <span />
          {property.is_active ? "Active" : "Inactive"}
        </span>
      </div>

      {/* Property information */}
      <section className="property-details-card">
        <div className="property-section-heading">
          <div>
            <h3>General information</h3>
            <p>Basic information about your property.</p>
          </div>

          <div className="property-section-actions">
            <button
              type="button"
              className="property-secondary-button"
              onClick={() => setShowEditModal(true)}
            >
              <FiEdit />
              Edit property
            </button>

            {property.is_active && (
              <button
                type="button"
                className="property-deactivate-button"
                onClick={() => setShowDeactivateModal(true)}
              >
                Deactivate property
              </button>
            )}
          </div>
        </div>

        <div className="property-details-grid">
          <div className="property-detail-item">
            <span>Property name</span>
            <strong>{property.name}</strong>
          </div>

          <div className="property-detail-item">
            <span>Contact number</span>
            <strong>
              <FiPhone />
              {property.contact_number || "Not provided"}
            </strong>
          </div>

          <div className="property-detail-item property-detail-full">
            <span>Complete address</span>
            <strong>
              <FiMapPin />
              {property.address}
            </strong>
          </div>

          <div className="property-detail-item">
            <span>City</span>
            <strong>{property.city}</strong>
          </div>

          <div className="property-detail-item">
            <span>State</span>
            <strong>{property.state}</strong>
          </div>

          <div className="property-detail-item">
            <span>Pincode</span>
            <strong>{property.pincode}</strong>
          </div>

          <div className="property-detail-item">
            <span>Created on</span>
            <strong>
              {property.created_at
                ? new Date(property.created_at).toLocaleDateString("en-IN")
                : "Not available"}
            </strong>
          </div>
        </div>
      </section>

      {/* Billing configuration */}
      <section className="property-details-card">
        <div className="property-section-heading">
          <div>
            <h3>Billing configuration</h3>
            <p>Configure the rent collection cycle for this property.</p>
          </div>

          <button
            className="property-secondary-button"
            onClick={() => setShowBillingModal(true)}
          >
            <FiSettings />
            Configure billing
          </button>
        </div>

        <div className="property-details-grid">
          <div className="property-detail-item">
            <span>Monthly rent due day</span>
            <strong>
              <FiCalendar />
              {billingSettings?.rent_due_day
                ? `Day ${billingSettings.rent_due_day} of every month`
                : "Not configured"}
            </strong>
          </div>

          <div className="property-detail-item">
            <span>Default notice period</span>
            <strong>
              {billingSettings?.default_notice_days != null
                ? `${billingSettings.default_notice_days} days`
                : "Not configured"}
            </strong>
          </div>
        </div>
      </section>
      {/* Success message */}
      {successMessage && (
        <div className="property-success-message" role="status">
          {successMessage}
        </div>
      )}

      {/* Edit Property Modal */}
      {showEditModal && (
        <EditPropertyModal
          property={property}
          onClose={() => setShowEditModal(false)}
          onUpdated={handlePropertyUpdated}
        />
      )}
      {showBillingModal && (
        <BillingSettingsModal
          propertyId={property.id}
          settings={billingSettings}
          onClose={() => setShowBillingModal(false)}
          onUpdated={handleBillingUpdated}
        />
      )}

      {showDeactivateModal && (
        <DeactivatePropertyModal
          property={property}
          onClose={() => setShowDeactivateModal(false)}
          onDeactivated={handlePropertyDeactivated}
        />
      )}
    </div>
  );
}

export default PropertyDetails;
