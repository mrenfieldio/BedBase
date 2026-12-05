
import {
    FiArrowUpRight,
    FiArrowDownLeft,
    FiPlus,
    FiUsers,
    FiHome,
    FiCreditCard,
    FiFileText,
} from "react-icons/fi";

const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
    }).format(Number(amount || 0));
};

const formatDate = (date) => {
    if (!date) return "Date unavailable";

    return new Date(`${date}T00:00:00`).toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
};

const formatPaymentDate = (date) => {
    if (!date) return "Date unavailable";

    return new Date(date).toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });
};

const getDueStatus = (dueDate) => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const due = new Date(`${dueDate}T00:00:00`);
    const difference = Math.ceil(
        (due - today) / (1000 * 60 * 60 * 24)
    );

    if (difference < 0) return "Overdue";
    if (difference <= 3) return "Due Soon";

    return "Upcoming";
};

const DashboardActivity = ({
    upcomingDues = [],
    recentPayments = [],
}) => {
    return (
        <div className="dashboard-activity-grid">

            {/* Upcoming Rent Dues */}
            <section className="dashboard-activity-card dues-card">

                <div className="activity-card-heading">
                    <div>
                        <h5>Upcoming Rent Dues</h5>
                        <p>Residents with pending rent</p>
                    </div>

                    <button className="activity-view-button">
                        View All
                    </button>
                </div>

                <div className="dues-list">

                    {upcomingDues.length > 0 ? (
                        upcomingDues.map((due) => {
                            const dueStatus = getDueStatus(due.due_date);

                            return (
                                <div className="due-item" key={due.id}>

                                    <div className="activity-avatar">
                                        {due.resident_name?.charAt(0) || "R"}
                                    </div>

                                    <div className="due-details">
                                        <strong>
                                            {due.resident_name}
                                        </strong>

                                        <span>
                                            {due.property_name}
                                            {" · "}
                                            {due.invoice_number}
                                        </span>

                                        <small>
                                            Due: {formatDate(due.due_date)}
                                        </small>
                                    </div>

                                    <div className="due-amount">
                                        <strong>
                                            {formatCurrency(
                                                due.outstanding_amount
                                            )}
                                        </strong>

                                        <span
                                            className={`due-status ${dueStatus
                                                .toLowerCase()
                                                .replace(" ", "-")}`}
                                        >
                                            {dueStatus}
                                        </span>
                                    </div>

                                </div>
                            );
                        })
                    ) : (
                        <div className="activity-empty-state">
                            <p>No pending rent dues.</p>
                        </div>
                    )}

                </div>
            </section>


            {/* Recent Payments */}
            <section className="dashboard-activity-card payments-card">

                <div className="activity-card-heading">
                    <div>
                        <h5>Recent Payments</h5>
                        <p>Latest successful transactions</p>
                    </div>

                    <button className="activity-view-button">
                        View All
                    </button>
                </div>

                <div className="payments-list">

                    {recentPayments.length > 0 ? (
                        recentPayments.map((payment) => (
                            <div
                                className="payment-item"
                                key={payment.id}
                            >

                                <div className="payment-icon">
                                    <FiArrowDownLeft />
                                </div>

                                <div className="payment-details">
                                    <strong>
                                        {payment.resident_name}
                                    </strong>

                                    <span>
                                        {payment.property_name}
                                        {" · "}
                                        {payment.payment_method.replace(
                                            "_",
                                            " "
                                        )}
                                    </span>

                                    <small>
                                        {formatPaymentDate(
                                            payment.payment_date
                                        )}
                                    </small>
                                </div>

                                <strong className="payment-amount">
                                    +{formatCurrency(payment.amount)}
                                </strong>

                            </div>
                        ))
                    ) : (
                        <div className="activity-empty-state">
                            <p>No recent payments found.</p>
                        </div>
                    )}

                </div>
            </section>


            {/* Quick Actions */}
            <section className="dashboard-activity-card quick-actions-card">

                <div className="activity-card-heading">
                    <div>
                        <h5>Quick Actions</h5>
                        <p>Common management tasks</p>
                    </div>
                </div>

                <div className="quick-actions-list">

                    <button>
                        <span className="quick-action-icon">
                            <FiPlus />
                        </span>
                        <span>Add Resident</span>
                        <FiArrowUpRight className="quick-action-arrow" />
                    </button>

                    <button>
                        <span className="quick-action-icon">
                            <FiHome />
                        </span>
                        <span>Add Property</span>
                        <FiArrowUpRight className="quick-action-arrow" />
                    </button>

                    <button>
                        <span className="quick-action-icon">
                            <FiCreditCard />
                        </span>
                        <span>Record Payment</span>
                        <FiArrowUpRight className="quick-action-arrow" />
                    </button>

                    <button>
                        <span className="quick-action-icon">
                            <FiFileText />
                        </span>
                        <span>Generate Invoice</span>
                        <FiArrowUpRight className="quick-action-arrow" />
                    </button>

                    <button>
                        <span className="quick-action-icon">
                            <FiUsers />
                        </span>
                        <span>Manage Staff</span>
                        <FiArrowUpRight className="quick-action-arrow" />
                    </button>

                </div>
            </section>

        </div>
    );
};

export default DashboardActivity;
