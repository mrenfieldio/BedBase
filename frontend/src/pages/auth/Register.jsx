import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import GoogleAuthButton from "../../components/GoogleAuthButton/GoogleAuthButton";
import { getCurrentUser } from "../../services/authService";
import { getDashboardPath } from "../../utils/authRedirect";
import {
  FaGoogle,
  FaBuilding,
  FaUsers,
  FaEnvelope,
  FaPhone,
  FaLock,
  FaEye,
  FaEyeSlash,
  FaUser,
  FaTicketAlt,
  FaCheckCircle,
} from "react-icons/fa";

import {
  registerOwner,
  loginUser,
  sendEmailOTP,
  verifyEmailOTP,
} from "../../services/authService";

import AuthLayout from "../../components/AuthLayout/AuthLayout";
import "./Register.css";

const Register = () => {
  const navigate = useNavigate();

  const [role, setRole] = useState("OWNER");
  const [showPassword, setShowPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [otpLoading, setOtpLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // OTP states
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [otpVerified, setOtpVerified] = useState(false);
  const [resendTimer, setResendTimer] = useState(0);

  const [formData, setFormData] = useState({
    full_name: "",
    email: "",
    phone: "",
    password: "",
    invitation_code: "",
    terms: false,
  });

  // Countdown for OTP resend
  useEffect(() => {
    if (resendTimer <= 0) return;

    const timer = setTimeout(() => {
      setResendTimer((previous) => previous - 1);
    }, 1000);

    return () => clearTimeout(timer);
  }, [resendTimer]);

  const handleChange = (e) => {
    const { name, value, checked, type } = e.target;

    // Email change invalidates previous frontend verification
    if (name === "email") {
      setOtp("");
      setOtpSent(false);
      setOtpVerified(false);
      setResendTimer(0);
      setSuccess("");
    }

    setFormData((previous) => ({
      ...previous,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  // SEND OTP
  const handleSendOTP = async () => {
    setError("");
    setSuccess("");

    const email = formData.email.trim().toLowerCase();

    if (!email) {
      setError("Please enter your email address.");
      return;
    }

    setOtpLoading(true);

    try {
      await sendEmailOTP(email);

      setOtpSent(true);
      setOtpVerified(false);
      setOtp("");
      setResendTimer(60);

      setSuccess("OTP sent successfully. Please check your Gmail inbox.");
    } catch (error) {
      const data = error.response?.data;

      setError(
        data?.email?.[0] ||
          data?.error ||
          data?.detail ||
          data?.non_field_errors?.[0] ||
          "Unable to send OTP. Please try again.",
      );
    } finally {
      setOtpLoading(false);
    }
  };

  // VERIFY OTP
  const handleVerifyOTP = async () => {
    setError("");
    setSuccess("");

    if (!/^\d{6}$/.test(otp)) {
      setError("Please enter a valid six-digit OTP.");
      return;
    }

    setOtpLoading(true);

    try {
      await verifyEmailOTP(formData.email.trim().toLowerCase(), otp);

      setOtpVerified(true);
      setSuccess("Email verified successfully!");
    } catch (error) {
      const data = error.response?.data;

      setError(
        data?.otp?.[0] ||
          data?.email?.[0] ||
          data?.non_field_errors?.[0] ||
          data?.detail ||
          "Invalid OTP. Please try again.",
      );
    } finally {
      setOtpLoading(false);
    }
  };

  // REGISTER OWNER
  const handleSubmit = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");

    if (role === "RESIDENT") {
      setError(
        "Residents must register through an invitation link provided by their PG Owner.",
      );
      return;
    }

    if (!otpVerified) {
      setError("Please verify your email before creating an account.");
      return;
    }

    if (!formData.terms) {
      setError("Please accept the terms and conditions.");
      return;
    }

    setLoading(true);

    try {
      await registerOwner({
        full_name: formData.full_name,
        email: formData.email.trim().toLowerCase(),
        phone: formData.phone,
        password: formData.password,
      });

      // Existing login flow retained
      await loginUser({
        email: formData.email.trim().toLowerCase(),
        password: formData.password,
      });

      navigate("/login");
    } catch (error) {
      const data = error.response?.data;

      setError(
        data?.email?.[0] ||
          data?.phone?.[0] ||
          data?.password?.[0] ||
          data?.detail ||
          data?.non_field_errors?.[0] ||
          "Registration failed. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  };
  const handleGoogleSuccess = async () => {
    try {
        const user = await getCurrentUser();

        const destination = getDashboardPath(
            user,
            user.memberships || []
        );

        console.log("Authenticated user:", user);
        console.log("Redirect destination:", destination);

        navigate(destination, { replace: true });

    } catch (error) {
        console.error("Google registration redirect error:", error);

        setError(
            "Registration successful, but unable to load your dashboard."
        );
    }
};

  const handleGoogleError = (message) => {
    setError(message);
  };

  const handleGoogleSignup = () => {
    alert("Google authentication will be integrated later.");
  };

  return (
    <AuthLayout pageType="register">
      <div className="register-heading">
        <h2>Create an Account</h2>
        <p>Join PG Management Application</p>
      </div>

      <form onSubmit={handleSubmit} className="register-form">
        {/* ROLE SELECTION */}
        <div className="register-role-section">
          <label className="register-section-label">
            I want to register as
          </label>

          <div className="register-role-grid">
            <button
              type="button"
              className={`register-role-card ${
                role === "OWNER" ? "selected" : ""
              }`}
              onClick={() => setRole("OWNER")}
            >
              <FaBuilding className="role-card-icon" />

              <span className="role-card-content">
                <strong>PG Owner</strong>
                <small>Register and manage your PG properties.</small>
              </span>

              <span className="role-radio">{role === "OWNER" && "✓"}</span>
            </button>

            <button
              type="button"
              className={`register-role-card ${
                role === "RESIDENT" ? "selected" : ""
              }`}
              onClick={() => setRole("RESIDENT")}
            >
              <FaUsers className="role-card-icon" />

              <span className="role-card-content">
                <strong>Resident</strong>
                <small>Join a PG using an invitation from the owner.</small>
              </span>

              <span className="role-radio">{role === "RESIDENT" && "✓"}</span>
            </button>
          </div>
        </div>

        {/* REGISTRATION FIELDS */}
        <div className="register-fields-grid">
          {/* FULL NAME */}
          <div className="register-field">
            <label htmlFor="full_name">Full Name</label>

            <div className="register-input-wrapper">
              <FaUser />

              <input
                id="full_name"
                type="text"
                name="full_name"
                placeholder="Enter your full name"
                value={formData.full_name}
                onChange={handleChange}
                autoComplete="name"
                required
              />
            </div>
          </div>

          {/* PHONE */}
          <div className="register-field">
            <label htmlFor="phone">Phone Number</label>

            <div className="register-input-wrapper">
              <FaPhone />

              <input
                id="phone"
                type="tel"
                name="phone"
                placeholder="Enter your phone number"
                value={formData.phone}
                onChange={handleChange}
                autoComplete="tel"
                required
              />
            </div>
          </div>

          {/* EMAIL */}

          {/* EMAIL */}
          <div className="register-field">
            <label htmlFor="email">Email Address</label>

            <div className="register-email-row">
              <div className="register-input-wrapper register-email-input">
                <FaEnvelope />

                <input
                  id="email"
                  type="email"
                  name="email"
                  placeholder="Enter your email address"
                  value={formData.email}
                  onChange={handleChange}
                  autoComplete="email"
                  disabled={otpSent}
                  required
                />
              </div>

              {!otpSent && (
                <button
                  type="button"
                  className="register-otp-btn"
                  onClick={handleSendOTP}
                  disabled={otpLoading}
                >
                  {otpLoading ? "Sending..." : "Verify"}
                </button>
              )}
            </div>

            {otpSent && !otpVerified && (
              <button
                type="button"
                className="register-change-email"
                onClick={() => {
                  setOtpSent(false);
                  setOtp("");
                  setOtpVerified(false);
                  setResendTimer(0);
                  setSuccess("");
                  setError("");
                }}
              >
                Change email address
              </button>
            )}

            {otpVerified && (
              <div className="register-verified-message">
                <FaCheckCircle />
                Email verified
              </div>
            )}
          </div>

          {/* OTP INPUT */}
          {otpSent && !otpVerified && (
            <div className="register-field">
              <label htmlFor="otp">Email Verification OTP</label>

              <div className="register-input-wrapper">
                <FaLock />

                <input
                  id="otp"
                  type="text"
                  name="otp"
                  placeholder="Enter 6-digit OTP"
                  value={otp}
                  onChange={(e) =>
                    setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))
                  }
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                />

                <button
                  type="button"
                  className="register-otp-btn"
                  onClick={handleVerifyOTP}
                  disabled={otpLoading || otp.length !== 6}
                >
                  {otpLoading ? "Checking..." : "Verify"}
                </button>
              </div>

              <small className="register-otp-info">
                OTP is valid for 5 minutes.
              </small>

              <button
                type="button"
                className="register-resend-btn"
                onClick={handleSendOTP}
                disabled={otpLoading || resendTimer > 0}
              >
                {resendTimer > 0
                  ? `Resend OTP in ${resendTimer}s`
                  : "Resend OTP"}
              </button>
            </div>
          )}

          {/* PASSWORD */}
          <div className="register-field">
            <label htmlFor="password">Password</label>

            <div className="register-input-wrapper">
              <FaLock />

              <input
                id="password"
                type={showPassword ? "text" : "password"}
                name="password"
                placeholder="Create a password"
                value={formData.password}
                onChange={handleChange}
                autoComplete="new-password"
                minLength={8}
                required
              />

              <button
                type="button"
                className="register-password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <FaEyeSlash /> : <FaEye />}
              </button>
            </div>
          </div>

          {/* RESIDENT INVITATION CODE */}
          {role === "RESIDENT" && (
            <div className="register-field register-invitation-field">
              <label htmlFor="invitation_code">Invitation Code</label>

              <div className="register-input-wrapper">
                <FaTicketAlt />

                <input
                  id="invitation_code"
                  type="text"
                  name="invitation_code"
                  placeholder="Enter your invitation code"
                  value={formData.invitation_code}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>
          )}
        </div>

        {/* FEEDBACK */}
        {error && (
          <div className="register-error-message" role="alert">
            {error}
          </div>
        )}

        {success && (
          <div className="register-success-message" role="status">
            {success}
          </div>
        )}

        {/* TERMS */}
        <div className="register-terms">
          <input
            type="checkbox"
            id="terms"
            name="terms"
            checked={formData.terms}
            onChange={handleChange}
            required
          />

          <label htmlFor="terms">
            I agree to the <Link to="/terms">Terms & Conditions</Link> and{" "}
            <Link to="/privacy">Privacy Policy</Link>.
          </label>
        </div>

        {/* CREATE ACCOUNT */}
        <button
          type="submit"
          className="register-submit-btn"
          disabled={loading || !otpVerified}
        >
          {loading ? "Creating Account..." : "Create Account"}
        </button>

        {/* DIVIDER */}
        <div className="register-divider">
          <span>Or continue with</span>
        </div>

        {/* GOOGLE */}
        {role === "OWNER" && (
          <GoogleAuthButton
            intent="signup"
            // phone={formData.phone}
            onSuccess={handleGoogleSuccess}
            onError={handleGoogleError}
          />
        )}

        {/* LOGIN LINK */}
        <p className="register-login-link">
          Already have an account? <Link to="/login">Login</Link>
        </p>
      </form>
    </AuthLayout>
  );
};

export default Register;
