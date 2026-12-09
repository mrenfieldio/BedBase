
import api from "./api";

// Get residents across all properties or a selected property
export const getOwnerResidents = async (filters = {}) => {
  const response = await api.get("/residents/", {
    params: filters,
  });

  return response.data;
};

// Get the logged-in resident's own profile
export const getMyResidentProfile = async () => {
  const response = await api.get("/residents/me/");
  return response.data;
};


// Get resident summary for all or selected properties
export const getOwnerResidentSummary = async (filters = {}) => {
  const response = await api.get("/residents/summary/", {
    params: filters,
  });

  return response.data;
};

// Send an invitation to a new resident
export const sendResidentInvitation = async (data) => {
  const response = await api.post(
    "/invitations/residents/send/",
    data
  );

  return response.data;
};