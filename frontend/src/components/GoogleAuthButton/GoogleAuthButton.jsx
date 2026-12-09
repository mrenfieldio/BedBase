import React, { useEffect, useRef, useState } from "react";
import { googleAuthentication } from "../../services/googleAuthService";

const GoogleAuthButton = ({
  intent = "login",
  phone = "",
  invitationToken = "",
  onSuccess,
  onError,
}) => {
  const buttonRef = useRef(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const initializeGoogle = () => {
      if (cancelled || !window.google?.accounts?.id || !buttonRef.current) {
        return;
      }

      buttonRef.current.innerHTML = "";

      window.google.accounts.id.initialize({
        client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID,

        callback: async (response) => {
          // Debug: Check whether phone number is passed
          console.log("Google signup intent:", intent);
          console.log("Phone number:", phone);

          if (!response.credential) {
            onError?.("Google did not return a credential.");
            return;
          }

          setLoading(true);

          try {
            const user = await googleAuthentication(
              response.credential,
              intent,
              phone,
              invitationToken,
            );

            onSuccess?.(user);
          } catch (error) {
            console.error("Google authentication error:", error);

            const errorData = error.response?.data;

            const message =
              errorData?.error ||
              errorData?.message ||
              errorData?.detail ||
              errorData?.phone ||
              "Google authentication failed. Please try again.";

            onError?.(Array.isArray(message) ? message[0] : message);
          } finally {
            setLoading(false);
          }
        },
      });

      window.google.accounts.id.renderButton(buttonRef.current, {
        theme: "outline",
        size: "large",
        shape: "rectangular",
        text: intent === "signup" ? "signup_with" : "signin_with",
        width: 280,
        logo_alignment: "left",
      });
    };

    // Load GIS script if it is not already available.
    if (window.google?.accounts?.id) {
      initializeGoogle();
    } else {
      let script = document.querySelector(
        'script[src="https://accounts.google.com/gsi/client"]',
      );

      if (!script) {
        script = document.createElement("script");
        script.src = "https://accounts.google.com/gsi/client";
        script.async = true;
        script.defer = true;
        document.head.appendChild(script);
      }

      script.addEventListener("load", initializeGoogle);

      // Handle script that was loaded before this component mounted.
      if (window.google?.accounts?.id) {
        initializeGoogle();
      }
    }

    return () => {
      cancelled = true;
    };
}, [intent, phone, invitationToken, onSuccess, onError]);

  return (
    <div className="google-auth-container">
      <div ref={buttonRef}></div>

      {loading && (
        <p className="google-auth-loading">Authenticating with Google...</p>
      )}
    </div>
  );
};

export default GoogleAuthButton;
