
import api from "./api";

// Get all stays belonging to the logged-in owner
export const getOwnerStays = async (filters = {}) => {
  const response = await api.get("/stays/", {
    params: filters,
  });

  return response.data;
};

// Allocate a room and bed to a resident
export const allocateResidentBed = async (allocationData) => {
  const response = await api.post("/stays/", allocationData);

  return response.data;
};

// Get a specific stay
export const getStayById = async (stayId) => {
  const response = await api.get(`/stays/${stayId}/`);

  return response.data;
};

// Check in a resident
export const checkInResident = async (stayId) => {
  const response = await api.post(`/stays/${stayId}/check-in/`);

  return response.data;
};

// Check out a resident
export const checkOutResident = async (stayId, data = {}) => {
  const response = await api.post(
    `/stays/${stayId}/check-out/`,
    data
  );

  return response.data;
};


// Get stay history of the logged-in resident
export const getMyStayHistory = async () => {
  const response = await api.get("/stays/my-history/");
  return response.data;
};