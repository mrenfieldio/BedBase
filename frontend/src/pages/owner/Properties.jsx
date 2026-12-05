import { useCallback, useEffect, useMemo, useState } from "react";
import {
  FiPlus,
  FiSearch,
  FiMapPin,
  FiPhone,
  FiCalendar,
  FiMoreHorizontal,
  FiHome,
  FiRefreshCw,
} from "react-icons/fi";
import AddPropertyModal from "./AddPropertyModal";
import { getOwnerProperties } from "../../services/propertyService";
import "./properties.css";
import { useNavigate } from "react-router-dom";
import ReactivatePropertyModal from "../../components/owner/ReactivatePropertyModal";

function Properties() {
  const [properties, setProperties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [cityFilter, setCityFilter] = useState("ALL");
  const [sortOrder, setSortOrder] = useState("NEWEST");
  const [showAddModal, setShowAddModal] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [selectedProperty, setSelectedProperty] = useState(null);
  const [showReactivateModal, setShowReactivateModal] = useState(false);

  const fetchProperties = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getOwnerProperties({
        include_inactive: true,
      });

      setProperties(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Properties API error:", err);

      setError(err.response?.data?.detail || "Unable to load properties.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProperties();
  }, [fetchProperties]);

  const handlePropertyCreated = async () => {
    await fetchProperties();
    setSuccessMessage("Property created successfully.");

    setTimeout(() => {
      setSuccessMessage("");
    }, 4000);
  };

  const handlePropertyReactivated = async () => {
    await fetchProperties();
    setSuccessMessage("Property reactivated successfully.");
  };

  const activeCount = properties.filter(
    (property) => property.is_active,
  ).length;

  const inactiveCount = properties.length - activeCount;

  const cities = useMemo(() => {
    return [
      ...new Set(properties.map((property) => property.city).filter(Boolean)),
    ].sort();
  }, [properties]);

  const filteredProperties = useMemo(() => {
    const searchValue = search.trim().toLowerCase();

    const result = properties.filter((property) => {
      const searchableText = [
        property.name,
        property.address,
        property.city,
        property.state,
        property.pincode,
        property.contact_number,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      const matchesSearch =
        !searchValue || searchableText.includes(searchValue);

      const matchesStatus =
        statusFilter === "ALL" ||
        (statusFilter === "ACTIVE" && property.is_active) ||
        (statusFilter === "INACTIVE" && !property.is_active);

      const matchesCity = cityFilter === "ALL" || property.city === cityFilter;

      return matchesSearch && matchesStatus && matchesCity;
    });

    return result.sort((a, b) => {
      if (sortOrder === "NAME") {
        return a.name.localeCompare(b.name);
      }

      if (sortOrder === "OLDEST") {
        return new Date(a.created_at) - new Date(b.created_at);
      }

      return new Date(b.created_at) - new Date(a.created_at);
    });
  }, [properties, search, statusFilter, cityFilter, sortOrder]);

  const tabs = [
    { label: "All properties", value: "ALL", count: properties.length },
    { label: "Active", value: "ACTIVE", count: activeCount },
    { label: "Inactive", value: "INACTIVE", count: inactiveCount },
  ];

  const formatLocation = (property) => {
    const address = (property.address || "").trim();
    const city = (property.city || "").trim();

    if (address.toLowerCase().endsWith(city.toLowerCase())) {
      return address;
    }

    return [address, city].filter(Boolean).join(", ");
  };

  if (loading) {
    return (
      <div className="properties-page">
        <div className="properties-loading">
          <FiRefreshCw className="loading-icon" />
          <span>Loading property portfolio...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="properties-page">
        <div className="properties-error">
          <p>{error}</p>
          <button onClick={fetchProperties}>Try again</button>
        </div>
      </div>
    );
  }

  return (
    <div className="properties-page">
      {/* Header */}
      <div className="properties-header">
        <div>
          <div className="properties-eyebrow">PROPERTY MANAGEMENT</div>
          <h2>Property portfolio</h2>
          <p>Manage your properties, locations and operating details.</p>
        </div>

        <button
          className="properties-add-button"
          type="button"
          onClick={() => setShowAddModal(true)}
        >
          <FiPlus />
          Add property
        </button>
      </div>
      {successMessage && (
        <div className="property-success-message" role="status">
          {successMessage}
        </div>
      )}

      {/* Portfolio overview */}
      <section className="portfolio-overview">
        <div className="portfolio-overview-heading">
          <div>
            <span className="overview-label">YOUR PORTFOLIO</span>
            <h3>Property overview</h3>
          </div>

          <span className="portfolio-updated">
            <span className="live-indicator" />
            Live data
          </span>
        </div>

        <div className="portfolio-metrics">
          <div className="portfolio-metric">
            <span>Total properties</span>
            <strong>{properties.length}</strong>
            <small>Across your portfolio</small>
          </div>

          <div className="portfolio-metric">
            <span>Active properties</span>
            <strong>{activeCount}</strong>
            <small>Currently operational</small>
          </div>

          <div className="portfolio-metric">
            <span>Inactive properties</span>
            <strong>{inactiveCount}</strong>
            <small>Not currently operational</small>
          </div>

          <div className="portfolio-metric portfolio-location-metric">
            <span>Locations</span>
            <strong>{cities.length}</strong>
            <small>Unique cities</small>
          </div>
        </div>
      </section>

      {/* Directory */}
      <section className="property-directory">
        <div className="directory-heading">
          <div>
            <h3>Properties</h3>
            <p>Your registered PGs and hostels</p>
          </div>

          <button
            className="directory-refresh"
            type="button"
            onClick={fetchProperties}
            title="Refresh properties"
          >
            <FiRefreshCw />
            Refresh
          </button>
        </div>

        {/* Tabs */}
        <div className="property-tabs">
          {tabs.map((tab) => (
            <button
              key={tab.value}
              type="button"
              className={
                statusFilter === tab.value
                  ? "property-tab active"
                  : "property-tab"
              }
              onClick={() => setStatusFilter(tab.value)}
            >
              {tab.label}
              <span>{tab.count}</span>
            </button>
          ))}
        </div>

        {/* Filters */}
        <div className="directory-toolbar">
          <div className="directory-search">
            <FiSearch />
            <input
              type="search"
              placeholder="Search by property, address or contact..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <select
            value={cityFilter}
            onChange={(event) => setCityFilter(event.target.value)}
            aria-label="Filter by city"
          >
            <option value="ALL">All cities</option>
            {cities.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>

          <select
            value={sortOrder}
            onChange={(event) => setSortOrder(event.target.value)}
            aria-label="Sort properties"
          >
            <option value="NEWEST">Recently added</option>
            <option value="OLDEST">Oldest first</option>
            <option value="NAME">Name A–Z</option>
          </select>
        </div>

        {/* Table */}
        <div className="property-table-wrapper">
          <table className="property-table">
            <thead>
              <tr>
                <th>PROPERTY</th>
                <th>LOCATION</th>
                <th>CONTACT</th>
                <th>RENT CONFIGURATION</th>
                <th>STATUS</th>
                <th aria-label="Actions">
                  <FiMoreHorizontal />
                </th>
              </tr>
            </thead>

            <tbody>
              {filteredProperties.map((property) => (
                <tr
                  key={property.id}
                  className="property-clickable-row"
                  onClick={() => navigate(`/owner/properties/${property.id}`)}
                >
                  <td>
                    <div className="property-identity">
                      <div className="property-table-icon">
                        <FiHome />
                      </div>

                      <div>
                        <strong>{property.name}</strong>
                        <span>Property #{property.id}</span>
                      </div>
                    </div>
                  </td>

                  <td>
                    <div className="property-table-location">
                      <FiMapPin />
                      <div>
                        <strong>{formatLocation(property)}</strong>
                        <span>
                          {property.state} · {property.pincode}
                        </span>
                      </div>
                    </div>
                  </td>

                  <td>
                    <div className="property-table-contact">
                      <FiPhone />
                      <span>{property.contact_number || "Not provided"}</span>
                    </div>
                  </td>

                  <td>
                    <div className="rent-configuration">
                      <FiCalendar />
                      <div>
                        <strong>
                          {property.rent_due_day
                            ? `Due on day ${property.rent_due_day}`
                            : "Not configured"}
                        </strong>
                        <span>Monthly rent cycle</span>
                      </div>
                    </div>
                  </td>

                  <td>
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
                  </td>

                  <td>
                    {!property.is_active ? (
                      <button
                        type="button"
                        className="property-reactivate-btn"
                        onClick={(event) => {
                          event.stopPropagation();
                          setSelectedProperty(property);
                          setShowReactivateModal(true);
                        }}
                      >
                        Reactivate
                      </button>
                    ) : (
                      <button
                        className="property-row-action"
                        type="button"
                        title="Property details"
                        onClick={(event) => {
                          event.stopPropagation();
                          navigate(`/owner/properties/${property.id}`);
                        }}
                      >
                        <FiMoreHorizontal />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {filteredProperties.length === 0 && (
            <div className="directory-empty">
              <FiHome />
              <h4>No properties found</h4>
              <p>Try changing your search or filters.</p>
            </div>
          )}
        </div>

        <div className="directory-footer">
          <span>
            Showing {filteredProperties.length} of {properties.length}{" "}
            properties
          </span>
          <span>
            Sorted by{" "}
            {sortOrder === "NAME"
              ? "name"
              : sortOrder === "OLDEST"
                ? "oldest"
                : "recently added"}
          </span>
        </div>
      </section>

      {showAddModal && (
        <AddPropertyModal
          onClose={() => setShowAddModal(false)}
          onCreated={handlePropertyCreated}
        />
      )}

      {showReactivateModal && selectedProperty && (
        <ReactivatePropertyModal
          property={selectedProperty}
          onClose={() => {
            setShowReactivateModal(false);
            setSelectedProperty(null);
          }}
          onReactivated={handlePropertyReactivated}
        />
      )}
    </div>
  );
}

export default Properties;
