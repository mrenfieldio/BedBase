
import { useEffect, useRef, useState } from "react";
import {
  FiHome,
  FiSearch,
  FiBell,
  FiChevronDown,
  FiUser,
  FiSettings,
  FiLogOut,
  FiCheck,
} from "react-icons/fi";

import { useNavigate, useSearchParams } from "react-router-dom";
import { getCurrentUser, logoutUser } from "../../services/authService";
import { getOwnerProperties } from "../../services/propertyService";

function OwnerNavbar() {
  const [properties, setProperties] = useState([]);
  const [ownerName, setOwnerName] = useState("");
  const [selectedProperty, setSelectedProperty] = useState("all");

  const [propertyDropdownOpen, setPropertyDropdownOpen] = useState(false);
  const [propertySearch, setPropertySearch] = useState("");

  const [profileOpen, setProfileOpen] = useState(false);
  const [propertyError, setPropertyError] = useState("");

  const propertyDropdownRef = useRef(null);

  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  useEffect(() => {
    const fetchProperties = async () => {
      try {
        const data = await getOwnerProperties();
        setProperties(Array.isArray(data) ? data : data.results || []);

        const propertyId = searchParams.get("property_id");

        const user = await getCurrentUser();
        setOwnerName(user.full_name || user.email || "Owner");

        if (
          propertyId &&
          data.some((property) => String(property.id) === propertyId)
        ) {
          setSelectedProperty(propertyId);
        } else {
          setSelectedProperty("all");
        }
      } catch (error) {
        console.error("Unable to fetch navbar data:", error);
        setPropertyError("Unable to load properties");
      }
    };

    fetchProperties();
  }, []);

  // Close property dropdown when clicking outside
  useEffect(() => {
    const handleOutsideClick = (event) => {
      if (
        propertyDropdownRef.current &&
        !propertyDropdownRef.current.contains(event.target)
      ) {
        setPropertyDropdownOpen(false);
      }
    };

    document.addEventListener("mousedown", handleOutsideClick);

    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
    };
  }, []);

  const ownerInitials = ownerName
    .split(" ")
    .filter(Boolean)
    .map((word) => word[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const selectedPropertyName =
    selectedProperty === "all"
      ? "All Properties"
      : properties.find(
          (property) => String(property.id) === selectedProperty
        )?.name || "Select Property";

  const filteredProperties = properties.filter((property) =>
    property.name.toLowerCase().includes(propertySearch.toLowerCase())
  );

  const handlePropertyChange = (value) => {
    setSelectedProperty(value);
    setPropertyDropdownOpen(false);
    setPropertySearch("");

    const updatedParams = new URLSearchParams(searchParams);

    if (value === "all") {
      updatedParams.delete("property_id");
    } else {
      updatedParams.set("property_id", value);
    }

    setSearchParams(updatedParams);
  };

  const handleLogout = async () => {
    setProfileOpen(false);

    try {
      await logoutUser();
    } catch (error) {
      console.error("Logout API request failed:", error);
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("refresh_token");
      navigate("/login", { replace: true });
    }
  };

  return (
    <header className="owner-navbar">

      {/* Custom Property Dropdown */}
      <div className="property-dropdown-wrapper" ref={propertyDropdownRef}>
        <button
          type="button"
          className={`property-dropdown-trigger ${
            propertyDropdownOpen ? "dropdown-active" : ""
          }`}
          onClick={() => setPropertyDropdownOpen((prev) => !prev)}
          aria-expanded={propertyDropdownOpen}
          aria-haspopup="listbox"
        >
          <FiHome className="property-home-icon" />

          <span className="selected-property-name">
            {selectedPropertyName}
          </span>

          <FiChevronDown
            className={`property-chevron ${
              propertyDropdownOpen ? "chevron-open" : ""
            }`}
          />
        </button>

        {propertyDropdownOpen && (
          <div className="property-dropdown-menu">

            <div className="property-dropdown-search">
              <FiSearch />
              <input
                type="search"
                placeholder="Search properties..."
                value={propertySearch}
                onChange={(e) => setPropertySearch(e.target.value)}
                autoFocus
              />
            </div>

            <div className="property-dropdown-options" role="listbox">
              <button
                type="button"
                className={`property-dropdown-option ${
                  selectedProperty === "all" ? "selected" : ""
                }`}
                onClick={() => handlePropertyChange("all")}
                role="option"
                aria-selected={selectedProperty === "all"}
              >
                <span>All Properties</span>
                {selectedProperty === "all" && <FiCheck />}
              </button>

              {filteredProperties.map((property) => (
                <button
                  type="button"
                  key={property.id}
                  className={`property-dropdown-option ${
                    selectedProperty === String(property.id)
                      ? "selected"
                      : ""
                  }`}
                  onClick={() =>
                    handlePropertyChange(String(property.id))
                  }
                  role="option"
                  aria-selected={
                    selectedProperty === String(property.id)
                  }
                >
                  <span>{property.name}</span>

                  {selectedProperty === String(property.id) && (
                    <FiCheck />
                  )}
                </button>
              ))}

              {filteredProperties.length === 0 && (
                <div className="property-no-results">
                  No properties found
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {propertyError && (
        <span className="text-danger small">{propertyError}</span>
      )}

      {/* Navbar Search */}
      <div className="navbar-search">
        <FiSearch />
        <input
          type="search"
          placeholder="Search residents, rooms, invoices..."
        />
      </div>

      {/* Notifications */}
      <button className="navbar-icon-button" aria-label="Notifications">
        <FiBell />
        <span className="notification-dot" />
      </button>

      {/* Owner Profile */}
      <div className="navbar-profile-wrapper">
        <button
          className="navbar-profile"
          onClick={() => setProfileOpen(!profileOpen)}
        >
          <div className="profile-avatar">{ownerInitials || "OW"}</div>

          <span className="profile-name">
            {ownerName || "Loading..."}
          </span>

          <FiChevronDown className="profile-chevron" />
        </button>

        {profileOpen && (
          <div className="profile-dropdown">
            <button onClick={() => navigate("/owner/settings")}>
              <FiUser /> My Profile
            </button>

            <button onClick={() => navigate("/owner/settings")}>
              <FiSettings /> Settings
            </button>

            <div className="dropdown-divider" />

            <button onClick={handleLogout}>
              <FiLogOut /> Logout
            </button>
          </div>
        )}
      </div>
    </header>
  );
}

export default OwnerNavbar;
