
import api from "./api";

// Get floor-wise room and bed summary for a property
export const getFloorSummary = async (propertyId) => {
  const response = await api.get("/floors/summary/", {
    params: {
      property_id: propertyId,
    },
  });

return response.data;
};


// Get rooms for a selected property and floor
export const getRoomsByFloor = async (propertyId, floor) => {
  const response = await api.get("/rooms/", {
    params: {
      property_id: propertyId,
      floor: floor,
    },
  });

  return response.data;
};

