
import api from "./api";

export const getOwnerProperties = async (filters = {}) => {
    const response = await api.get("/properties/", {
        params: filters,
    });

    return response.data;
};

export const createProperty = async (propertyData) => {
    const response = await api.post("/properties/", propertyData);
    return response.data;
};

export const getPropertyById = async (propertyId) => {
  const response = await api.get(`/properties/${propertyId}/`);
  return response.data;
};

export const updateProperty = async (propertyId, propertyData) => {
    const response = await api.patch(
        `/properties/${propertyId}/`,
        propertyData
    );

    return response.data;
};

export const deactivateProperty = async (propertyId) => {
    const response = await api.delete(`/properties/${propertyId}/`);
    return response.data;
};

export const getPropertyBillingSettings = async (propertyId) => {
    const response = await api.get(
        `/properties/${propertyId}/billing-settings/`
    );

    return response.data;
};

export const reactivateProperty = async (propertyId) => {
  const response = await api.patch(
    `/properties/${propertyId}/reactivate/`
  );

  return response.data;
};

export const updatePropertyBillingSettings = async (
    propertyId,
    settings
) => {
    const response = await api.patch(
        `/properties/${propertyId}/billing-settings/`,
        settings
    );

    return response.data;
};
