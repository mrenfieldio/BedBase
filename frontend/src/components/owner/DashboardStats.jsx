
import {
    FiHome,
    FiUsers,
    FiTrendingUp,
    FiAlertCircle,
} from "react-icons/fi";

function formatCurrency(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
    }).format(Number(value || 0));
}

function DashboardStats({ summary }) {
    const stats = [
        {
            title: "Total Properties",
            value: summary.total_properties,
            subtitle: "Properties managed",
            icon: FiHome,
            color: "blue",
        },
        {
            title: "Occupied Beds",
            value: `${summary.occupied_beds} / ${summary.total_beds}`,
            subtitle: `${summary.occupancy_percentage}% occupancy rate`,
            icon: FiUsers,
            color: "purple",
        },
        {
            title: "Monthly Collection",
            value: formatCurrency(summary.monthly_collection),
            subtitle: "Rent collected this month",
            icon: FiTrendingUp,
            color: "green",
        },
        {
            title: "Pending Rent",
            value: formatCurrency(summary.pending_rent),
            subtitle: "Outstanding rent",
            icon: FiAlertCircle,
            color: "orange",
        },
    ];

    return (
        <div className="dashboard-stats-grid">
            {stats.map((stat) => {
                const Icon = stat.icon;

                return (
                    <div className="dashboard-stat-card" key={stat.title}>
                        <div className="dashboard-stat-top">
                            <span className="dashboard-stat-title">
                                {stat.title}
                            </span>

                            <div className={`dashboard-stat-icon ${stat.color}`}>
                                <Icon />
                            </div>
                        </div>

                        <h3>{stat.value}</h3>
                        <p>{stat.subtitle}</p>
                    </div>
                );
            })}
        </div>
    );
}

export default DashboardStats;
