
import api from "./api";

export const googleAuthentication = async (
  credential,
  intent = "login",
  phone = "",
  invitationToken = ""
) => {
  const payload = {
    credential,
    intent,
  };

  // Phone is required only when supplied.
  if (phone) {
    payload.phone = phone;
  }

  // Include invitation token for resident registration.
  if (invitationToken) {
    payload.invitation_token = invitationToken;
  }

  const response = await api.post("/accounts/google/", payload);

  const { access, refresh, user } = response.data;

  if (!access || !refresh || !user) {
    throw new Error("Invalid authentication response from server.");
  }

  sessionStorage.setItem("access_token", access);
  sessionStorage.setItem("refresh_token", refresh);

  return response.data;
};
