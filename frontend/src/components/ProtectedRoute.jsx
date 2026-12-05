
import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { getCurrentUser } from "../services/authService";

function ProtectedRoute({ children, allowedRoles = ["OWNER"] }) {
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    let isActive = true;

    const verifyUser = async () => {
      const accessToken = sessionStorage.getItem("access_token");

      if (!accessToken) {
        if (isActive) setStatus("unauthenticated");
        return;
      }

      try {
        const user = await getCurrentUser();

        if (!isActive) return;

        if (!allowedRoles.includes(user.account_type)) {
          setStatus("unauthorized");
          return;
        }

        setStatus("authenticated");
      } catch (error) {
        if (!isActive) return;

        console.error("Authentication verification failed:", error);

        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("refresh_token");

        setStatus("unauthenticated");
      }
    };

    verifyUser();

    return () => {
      isActive = false;
    };
  }, [allowedRoles]);

  if (status === "loading") {
    return (
      <div className="auth-loading">
        <p>Verifying your session...</p>
      </div>
    );
  }

  if (status === "unauthenticated") {
    return <Navigate to="/login" replace />;
  }

  if (status === "unauthorized") {
    return <Navigate to="/" replace />;
  }

  return children;
}

export default ProtectedRoute;
