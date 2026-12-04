
import api from "./api";

export const googleAuthentication = async (
  credential,
  intent = "login",
  phone = ""
) => {
  const response = await api.post("/accounts/google/", {
    credential,
    intent,
    phone,
  });

  const { access, refresh, user } = response.data;

  sessionStorage.setItem("access_token", access);
  sessionStorage.setItem("refresh_token", refresh);

  return user;
};
