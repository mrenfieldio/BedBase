
import api from "./api";

export const getOwnerDashboardSummary = async (filters = {}) => {
    const response = await api.get("/dashboard/owner/", {
        params: filters,
    });

    return response.data.summary;
};

export const getMonthlyCollection = async (filters = {}) => {
    const response = await api.get(
        "/payments/analytics/monthly-collection/",
        {
            params: filters,
        }
    );

    return response.data.monthly_collection;
};

// Get invoices with outstanding rent
export const getUpcomingDues = async (filters = {}) => {
    const response = await api.get("/payments/invoices/", {
        params: {
            ...filters,
            due: true,
        },
    });

    return response.data;
};

// Get the latest successful payments
export const getRecentPayments = async (filters = {}) => {
    const response = await api.get("/payments/", {
        params: {
            ...filters,
            recent: true,
        },
    });

    return response.data;
};
