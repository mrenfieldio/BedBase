
import {
    ResponsiveContainer,
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    PieChart,
    Pie,
    Cell,
} from "recharts";

const occupancyData = [
    { name: "Occupied", value: 86 },
    { name: "Available", value: 14 },
];

const occupancyColors = ["#2563eb", "#e5e7eb"];

const formatCurrency = (value) =>
    new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0,
    }).format(Number(value || 0));

function DashboardCharts({ monthlyCollection = [], summary }) {
    const rentData = monthlyCollection.map((item) => ({
        month: new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
            "en-IN",
            { month: "short" }
        ),
        collection: Number(item.net_collection),
    }));

    const occupiedBeds = summary?.occupied_beds || 0;
    const availableBeds = Math.max(
        0,
        (summary?.total_beds || 0) - occupiedBeds
    );

    const actualOccupancyData = [
        { name: "Occupied", value: occupiedBeds },
        { name: "Available", value: availableBeds },
    ];

    const occupancyPercentage = summary?.occupancy_percentage || 0;

    return (
        <div className="dashboard-charts-grid">

            {/* Monthly Rent Collection */}
            <div className="dashboard-chart-card">
                <div className="dashboard-chart-heading">
                    <div>
                        <h5>Rent Collection Trend</h5>
                        <p>Monthly net collection after refunds</p>
                    </div>

                    <span className="chart-period-label">
                        Last 6 months
                    </span>
                </div>

                <div className="rent-chart">
                    <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={rentData}>
                            <defs>
                                <linearGradient
                                    id="rentGradient"
                                    x1="0"
                                    y1="0"
                                    x2="0"
                                    y2="1"
                                >
                                    <stop
                                        offset="0%"
                                        stopColor="#2563eb"
                                        stopOpacity={0.2}
                                    />
                                    <stop
                                        offset="100%"
                                        stopColor="#2563eb"
                                        stopOpacity={0}
                                    />
                                </linearGradient>
                            </defs>

                            <CartesianGrid
                                strokeDasharray="3 3"
                                vertical={false}
                                stroke="#eef2f7"
                            />

                            <XAxis
                                dataKey="month"
                                axisLine={false}
                                tickLine={false}
                                tick={{ fill: "#64748b", fontSize: 12 }}
                            />

                            <YAxis
                                axisLine={false}
                                tickLine={false}
                                tick={{ fill: "#64748b", fontSize: 11 }}
                                tickFormatter={(value) =>
                                    `₹${value / 1000}k`
                                }
                            />

                            <Tooltip
                                formatter={(value) => [
                                    formatCurrency(value),
                                    "Net collection",
                                ]}
                            />

                            <Area
                                type="monotone"
                                dataKey="collection"
                                stroke="#2563eb"
                                strokeWidth={2.5}
                                fill="url(#rentGradient)"
                            />
                        </AreaChart>
                    </ResponsiveContainer>
                </div>
            </div>

            {/* Bed Occupancy */}
            <div className="dashboard-chart-card">
                <div className="dashboard-chart-heading">
                    <div>
                        <h5>Bed Occupancy</h5>
                        <p>Current bed availability</p>
                    </div>
                </div>

                <div className="occupancy-chart">
                    <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                            <Pie
                                data={actualOccupancyData}
                                dataKey="value"
                                nameKey="name"
                                cx="50%"
                                cy="50%"
                                innerRadius={65}
                                outerRadius={88}
                                paddingAngle={3}
                                stroke="none"
                            >
                                {actualOccupancyData.map((entry, index) => (
                                    <Cell
                                        key={entry.name}
                                        fill={occupancyColors[index]}
                                    />
                                ))}
                            </Pie>

                            <Tooltip />
                        </PieChart>
                    </ResponsiveContainer>

                    <div className="occupancy-center">
                        <strong>{occupancyPercentage}%</strong>
                        <span>Occupied</span>
                    </div>
                </div>

                <div className="occupancy-legend">
                    <span>
                        <i className="legend-dot occupied-dot" />
                        Occupied: {occupiedBeds} beds
                    </span>

                    <span>
                        <i className="legend-dot available-dot" />
                        Available: {availableBeds} beds
                    </span>
                </div>
            </div>

        </div>
    );
}

export default DashboardCharts;
