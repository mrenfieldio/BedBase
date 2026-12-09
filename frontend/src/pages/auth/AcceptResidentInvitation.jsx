import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import api from "../../services/api";
import { loginUser, getCurrentUser } from "../../services/authService";
import GoogleAuthButton from "../../components/GoogleAuthButton/GoogleAuthButton";

function AcceptResidentInvitation() {
  const { token } = useParams();
  const navigate = useNavigate();

  const [invitation, setInvitation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [formData, setFormData] = useState({
    full_name: "",
    phone: "",
    password: "",
    confirm_password: "",
  });

  // ==========================================
  // 1. GOOGLE AUTHENTICATION SUCCESS
  // ==========================================
  const handleGoogleSuccess = (user) => {
    try {
      if (!user?.access || !user?.refresh) {
        setError("Google authentication did not return valid tokens.");
        return;
      }

      // Store JWT tokens
      sessionStorage.setItem("access_token", user.access);
      sessionStorage.setItem("refresh_token", user.refresh);

      setError("");

      // Redirect based on account type
      if (user.user?.account_type !== "RESIDENT") {
        setError("This account is not registered as a resident.");
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("refresh_token");
        return;
      }

      navigate("/resident/dashboard", { replace: true });
    } catch (err) {
      console.error("Google registration error:", err);
      setError("Unable to complete Google registration.");
    }
  };

  // ==========================================
  // 2. GOOGLE AUTHENTICATION ERROR
  // ==========================================
  const handleGoogleError = (message) => {
    setError(message || "Google authentication failed.");
  };

  // ==========================================
  // 3. VALIDATE RESIDENT INVITATION
  // ==========================================
  useEffect(() => {
    let cancelled = false;

    const validateInvitation = async () => {
      try {
        const response = await api.get(
          `/invitations/residents/validate/${token}/`,
        );

        if (!cancelled) {
          setInvitation(response.data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err.response?.data?.error ||
              err.response?.data?.detail ||
              "Invalid or expired invitation.",
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    validateInvitation();

    return () => {
      cancelled = true;
    };
  }, [token]);

  // ==========================================
  // 4. HANDLE FORM INPUTS
  // ==========================================
  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  // ==========================================
  // 5. PASSWORD-BASED REGISTRATION
  // ==========================================
  const handleSubmit = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");

    if (formData.password !== formData.confirm_password) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);

    try {
      const response = await api.post(
        `/invitations/residents/accept/${token}/`,
        {
          full_name: formData.full_name.trim(),
          phone: formData.phone.trim(),
          password: formData.password,
        },
      );

      console.log("Resident registration response:", response.data);

      // Automatically log in using the newly created account.
      await loginUser({
        email: invitation.email,
        password: formData.password,
      });

      // Retrieve authenticated user details.
      const user = await getCurrentUser();

      if (user?.account_type !== "RESIDENT") {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("refresh_token");

        throw new Error("Unable to verify your resident account.");
      }

      // Redirect to Resident Dashboard.
      navigate("/resident/dashboard", { replace: true });

      // Password registration currently does not return JWT tokens.
      // Automatic login will be added after updating the backend response.
    } catch (err) {
      const errorData = err.response?.data;

      const message =
        errorData?.error ||
        errorData?.detail ||
        errorData?.password?.[0] ||
        errorData?.phone?.[0] ||
        "Unable to complete registration. Please try again.";

      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  // ==========================================
  // 6. LOADING STATE
  // ==========================================
  if (loading) {
    return (
      <div className="container py-5 text-center">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>

        <p className="mt-3 text-muted">Validating your invitation...</p>
      </div>
    );
  }

  // ==========================================
  // 7. INVALID INVITATION
  // ==========================================
  if (!invitation) {
    return (
      <div className="container py-5">
        <div className="row justify-content-center">
          <div className="col-md-6">
            <div className="card border-0 shadow-sm">
              <div className="card-body text-center p-4">
                <h4>Invitation unavailable</h4>

                <p className="text-danger mt-3">
                  {error || "This invitation is invalid or expired."}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ==========================================
  // 8. REGISTRATION PAGE
  // ==========================================
  return (
    <div className="container py-5">
      <div className="row justify-content-center">
        <div className="col-md-6 col-lg-5">
          <div className="card border-0 shadow-sm">
            <div className="card-body p-4">
              <h3 className="mb-2">Join BedBase</h3>

              <p className="text-muted mb-4">
                Complete your registration to join your PG.
              </p>

              {/* PROPERTY AND INVITATION DETAILS */}
              <div className="bg-light rounded p-3 mb-4">
                <p className="mb-2">
                  <strong>Property:</strong> {invitation.property}
                </p>

                <p className="mb-0">
                  <strong>Email:</strong> {invitation.email}
                </p>
              </div>

              {/* ERROR MESSAGE */}
              {error && <div className="alert alert-danger">{error}</div>}

              {/* SUCCESS MESSAGE */}
              {success && <div className="alert alert-success">{success}</div>}

              {!success && (
                <>
                  {/* GOOGLE REGISTRATION */}
                  <div className="d-flex justify-content-center mb-3">
                    <GoogleAuthButton
                      intent="resident_invitation"
                      invitationToken={token}
                      onSuccess={handleGoogleSuccess}
                      onError={handleGoogleError}
                    />
                  </div>

                  {/* DIVIDER */}
                  <div className="d-flex align-items-center gap-3 my-4">
                    <hr className="flex-grow-1" />

                    <span className="text-muted small">
                      OR REGISTER WITH EMAIL
                    </span>

                    <hr className="flex-grow-1" />
                  </div>

                  {/* PASSWORD REGISTRATION */}
                  <form onSubmit={handleSubmit}>
                    <div className="mb-3">
                      <label className="form-label">Full Name</label>

                      <input
                        type="text"
                        name="full_name"
                        className="form-control"
                        placeholder="Enter your full name"
                        value={formData.full_name}
                        onChange={handleChange}
                        required
                      />
                    </div>

                    <div className="mb-3">
                      <label className="form-label">Phone Number</label>

                      <input
                        type="tel"
                        name="phone"
                        className="form-control"
                        placeholder="Enter your phone number"
                        value={formData.phone}
                        onChange={handleChange}
                        required
                      />
                    </div>

                    <div className="mb-3">
                      <label className="form-label">Password</label>

                      <input
                        type="password"
                        name="password"
                        className="form-control"
                        placeholder="Create a password"
                        value={formData.password}
                        onChange={handleChange}
                        required
                      />
                    </div>

                    <div className="mb-4">
                      <label className="form-label">Confirm Password</label>

                      <input
                        type="password"
                        name="confirm_password"
                        className="form-control"
                        placeholder="Confirm your password"
                        value={formData.confirm_password}
                        onChange={handleChange}
                        required
                      />
                    </div>

                    <button
                      type="submit"
                      className="btn btn-primary w-100"
                      disabled={submitting}
                    >
                      {submitting ? "Creating Account..." : "Create Account"}
                    </button>
                  </form>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AcceptResidentInvitation;
