import api from "./api";

export const registerOwner = async (userData) => {
    const response = await api.post(
        "/accounts/register/",
        userData
    );

    return response.data;
};

export const loginUser = async (credentials) => {
    const response = await api.post(
        "/accounts/login/",
        credentials
    );

    sessionStorage.setItem("access_token", response.data.access);
    sessionStorage.setItem("refresh_token", response.data.refresh);

    return response.data;
};

export const getCurrentUser = async () => {
    const accessToken = sessionStorage.getItem("access_token");

    const response = await api.get("/accounts/me/", {
        headers: {
            Authorization: `Bearer ${accessToken}`,
        },
    });

    return response.data.user;
};

export const logoutUser = async () => {
    const accessToken = sessionStorage.getItem("access_token");
    const refreshToken = sessionStorage.getItem("refresh_token");

    try {
        await api.post(
            "/accounts/logout/",
            { refresh: refreshToken },
            {
                headers: {
                    Authorization: `Bearer ${accessToken}`,
                },
            }
        );
    } finally {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("refresh_token");
    }
};


export const sendEmailOTP = async (email) => {
  const response = await api.post("/accounts/send-otp/", {
    email,
  });

  return response.data;
};


export const verifyEmailOTP = async (email, otp) => {
  const response = await api.post("/accounts/verify-otp/", {
    email,
    otp,
  });

  return response.data;
};