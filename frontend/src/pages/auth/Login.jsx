import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useNavigate } from "react-router-dom";
import { getDashboardPath } from "../../utils/authRedirect";
// import { getCurrentUser } from "../../services/authService";
import {
  FaGoogle,
  FaEnvelope,
  FaLock,
  FaEye,
  FaEyeSlash,
} from "react-icons/fa";
import GoogleAuthButton from "../../components/GoogleAuthButton/GoogleAuthButton";
import AuthLayout from "../../components/AuthLayout/AuthLayout";
import { loginUser, getCurrentUser } from "../../services/authService";
import "./Login.css";

const Login = () => {
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [formData, setFormData] = useState({
    email: "",
    password: "",
    remember_me: false,
  });

  const handleChange = (e) => {
    const { name, value, checked, type } = e.target;

    setFormData((previous) => ({
      ...previous,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setLoading(true);
    setError("");

    try {
      await loginUser({
        email: formData.email,
        password: formData.password,
      });

      const user = await getCurrentUser();

      console.log("Logged-in user:", user);

      if (user.account_type === "OWNER") {
        navigate("/owner/dashboard");
      } else if (user.account_type === "STAFF") {
        navigate("/staff/dashboard");
      } else if (user.account_type === "RESIDENT") {
        navigate("/resident/dashboard");
      } else if (user.account_type === "PLATFORM_ADMIN") {
        navigate("/platform-admin/dashboard");
      }
    } catch (error) {
      setError(error.response?.data?.detail || "Invalid email or password.");
    } finally {
      setLoading(false);
    }
  };

  // const handleGoogleLogin = () => {
  //   // Google OAuth integration will be added later.
  //   alert("Google authentication will be integrated later.");
  // };

  return (
    <AuthLayout pageType="login">
      <div className="login-heading">
        <h2>Login to Your Account</h2>
        <p>Access your PG Management dashboard</p>
      </div>

      <form onSubmit={handleSubmit} className="login-form">
       {error && (
    <div className="auth-error-message">
        <i className="bi bi-exclamation-circle"></i>
        <span>{error}</span>
    </div>
)}
        {/* EMAIL */}
        <div className="login-field">
          <label htmlFor="login-email">Email Address</label>

          <div className="login-input-wrapper">
            <FaEnvelope />

            <input
              id="login-email"
              type="email"
              name="email"
              placeholder="Enter your email address"
              value={formData.email}
              onChange={handleChange}
              autoComplete="email"
              required
            />
          </div>
        </div>

        {/* PASSWORD */}
        <div className="login-field">
          <label htmlFor="login-password">Password</label>

          <div className="login-input-wrapper">
            <FaLock />

            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              name="password"
              placeholder="Enter your password"
              value={formData.password}
              onChange={handleChange}
              autoComplete="current-password"
              required
            />

            <button
              type="button"
              className="login-password-toggle"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <FaEyeSlash /> : <FaEye />}
            </button>
          </div>
        </div>

        {/* REMEMBER ME AND FORGOT PASSWORD */}
        <div className="login-options">
          <label className="login-remember">
            <input
              type="checkbox"
              name="remember_me"
              checked={formData.remember_me}
              onChange={handleChange}
            />

            <span>Remember me</span>
          </label>

          <Link to="/forgot-password" className="forgot-password-link">
            Forgot Password?
          </Link>
        </div>

        {/* LOGIN BUTTON */}
        <button type="submit" className="login-submit-btn" disabled={loading}>
          {loading ? "Logging in..." : "Login"}
        </button>

        {/* DIVIDER */}
        <div className="login-divider">
          <span>Or continue with</span>
        </div>

        {/* GOOGLE LOGIN */}
        <GoogleAuthButton
          intent="login"
          onSuccess={async (user) => {
            try {
              const currentUser = await getCurrentUser();

              const destination = getDashboardPath(
                currentUser,
                currentUser.memberships || [],
              );

              navigate(destination, { replace: true });
            } catch (error) {
              setError("Login successful, but unable to load your profile.");
            }
          }}
          onError={(message) => setError(message)}
        />

        {/* REGISTER LINK */}
        <p className="login-register-link">
          Don't have an account? <Link to="/register">Register</Link>
        </p>
      </form>
    </AuthLayout>
  );
};

export default Login;
