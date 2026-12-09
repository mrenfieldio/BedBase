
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

  const data = response.data;

  console.log("Rooms API raw response:", data);

  // Support common Django REST Framework response formats
  if (Array.isArray(data)) {
    return data;
  }

  if (Array.isArray(data.results)) {
    return data.results;
  }

  if (Array.isArray(data.rooms)) {
    return data.rooms;
  }

  if (Array.isArray(data.data)) {
    return data.data;
  }

  if (Array.isArray(data.data?.results)) {
    return data.data.results;
  }

  console.error("Unexpected rooms API response:", data);

  return [];
};



// Create a room with automatically generated beds
export const createRoom = async (roomData) => {
  const response = await api.post("/rooms/", roomData);
  return response.data;
};

// Update an existing room
export const updateRoom = async (roomId, roomData) => {
  const response = await api.patch(`/rooms/${roomId}/`, roomData);
  return response.data;
};

// Get beds belonging to a specific room
export const getBedsByRoom = async (roomId) => {
  const response = await api.get("/beds/", {
    params: { room_id: roomId },
  });
  return response.data;
};

// Create a bed
export const createBed = async (bedData) => {
  const response = await api.post("/beds/", bedData);
  return response.data;
};

// Update a bed
export const updateBed = async (bedId, bedData) => {
  const response = await api.patch(`/beds/${bedId}/`, bedData);
  return response.data;
};

// Deactivate a bed
export const deactivateBed = async (bedId) => {
  const response = await api.delete(`/beds/${bedId}/`);
  return response.data;
};

// Reactivate an inactive bed
export const reactivateBed = async (bedId) => {
  const response = await api.patch(
    `/beds/${bedId}/reactivate/`
  );
  return response.data;
};
