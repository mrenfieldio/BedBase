
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FiCalendar, FiPlus } from "react-icons/fi";
import DashboardStats from "../../components/owner/DashboardStats";
import DashboardCharts from "../../components/owner/DashboardCharts";
import DashboardActivity from "../../components/owner/DashboardActivity";
import {getOwnerDashboardSummary, getMonthlyCollection,getUpcomingDues,getRecentPayments,} from "../../services/dashboardService";

function Dashboard() {
    const [searchParams] = useSearchParams();
    const propertyId = searchParams.get("property_id");

    const [summary, setSummary] = useState(null);
    const [monthlyCollection, setMonthlyCollection] = useState([]);
    const [upcomingDues, setUpcomingDues] = useState([]);
    const [recentPayments, setRecentPayments] = useState([]);

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        let isActive = true;

        const fetchDashboard = async () => {
            try {
                setLoading(true);
                setError("");

                const filters = propertyId
                    ? { property_id: propertyId }
                    : {};

                const [
                    summaryData,
                    collectionData,
                    duesData,
                    paymentsData,
                ] = await Promise.all([
                    getOwnerDashboardSummary(filters),
                    getMonthlyCollection({ ...filters, months: 6 }),
                    getUpcomingDues(filters),
                    getRecentPayments(filters),
                ]);

                if (isActive) {
                    setSummary(summaryData);
                    setMonthlyCollection(collectionData);
                    setUpcomingDues(duesData);
                    setRecentPayments(paymentsData);
                }
            } catch (err) {
                console.error("Dashboard API error:", err);

                if (isActive) {
                    setError(
                        err.response?.data?.detail ||
                        "Unable to load dashboard data."
                    );
                }
            } finally {
                if (isActive) {
                    setLoading(false);
                }
            }
        };

        fetchDashboard();

        return () => {
            isActive = false;
        };
    }, [propertyId]);

    if (loading) {
        return (
            <div className="dashboard-page">
                <p>Loading dashboard...</p>
            </div>
        );
    }

    if (error) {
        return (
            <div className="dashboard-page">
                <p className="text-danger">{error}</p>

                <button
                    className="btn btn-primary"
                    onClick={() => window.location.reload()}
                >
                    Retry
                </button>
            </div>
        );
    }

    return (
        <div className="dashboard-page">
            <div className="dashboard-heading">
                <div>
                    <h2>Good morning!</h2>
                    <p>
                        Here's what's happening with your properties today.
                    </p>
                </div>

                <div className="dashboard-heading-actions">
                    <button className="dashboard-date-button">
                        <FiCalendar />
                        <span>
                            {new Date().toLocaleDateString("en-IN", {
                                month: "long",
                                year: "numeric",
                            })}
                        </span>
                    </button>

                    <button className="dashboard-primary-button">
                        <FiPlus />
                        <span>Add Property</span>
                    </button>
                </div>
            </div>

            <DashboardStats summary={summary} />

            <DashboardCharts
                monthlyCollection={monthlyCollection}
                summary={summary}
            />

            <DashboardActivity
                upcomingDues={upcomingDues}
                recentPayments={recentPayments}
            />
        </div>
    );
}

export default Dashboard;
