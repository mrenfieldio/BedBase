
import React from "react";
import Navbar from "../navbar/Navbar";
import Footer from "../Footer/Footer";
import {
  FaBuilding,
  FaUsers,
  FaCreditCard,
  FaChartBar,
  FaBolt,
  FaLayerGroup,
  FaShieldAlt,
} from "react-icons/fa";

import pgRoom from "../../assets/images/pg-room.png";
import "./AuthLayout.css";

const AuthLayout = ({ children, pageType = "login" }) => {
  const isRegister = pageType === "register";

  const features = isRegister
    ? [
        { icon: <FaBuilding />, text: "Manage Multiple PGs" },
        { icon: <FaUsers />, text: "Add Managers & Accountants" },
        { icon: <FaCreditCard />, text: "Track Rent & Payments" },
        { icon: <FaChartBar />, text: "Reports & Analytics" },
      ]
    : [
        { icon: <FaBolt />, text: "Quick & Secure Access" },
        { icon: <FaLayerGroup />, text: "Manage Your PGs" },
        { icon: <FaUsers />, text: "Role-Based Dashboard" },
        { icon: <FaShieldAlt />, text: "Your Data is Always Safe" },
      ];

  return (
    <div className="auth-layout">
      <Navbar />

      <main className="auth-main">
        <div className="auth-split-container">

          {/* LEFT IMAGE PANEL */}
          <section
            className="auth-left"
            style={{ backgroundImage: `url(${pgRoom})` }}
          >
            <div className="auth-image-overlay"></div>

            <div className="auth-left-content">

              <div className="auth-brand">
                <div className="auth-brand-icon">
                  {/* <FaBuilding /> */}
                </div>

                {/* <span>
                  PG Management
                  <br />
                  Application
                </span> */}
              </div>

              <div className="auth-promo">
                <h1>
                  {isRegister
                    ? "Create Your Account"
                    : "Welcome Back"}
                </h1>

                <p>
                  {isRegister
                    ? "Get started with a smarter way to manage PG properties, staff, and residents."
                    : "Login to your account and manage your PG operations seamlessly."}
                </p>

                <div className="promo-features">
                  {features.map((feature, index) => (
                    <div className="promo-feature" key={index}>
                      <span className="feature-icon">
                        {feature.icon}
                      </span>
                      <span>{feature.text}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="auth-slider-dots">
                <span className="active"></span>
                <span></span>
                <span></span>
              </div>

            </div>
          </section>

          {/* RIGHT FORM PANEL */}
          <section className="auth-right">
            <div className="auth-form-container">
              {children}
            </div>
          </section>

        </div>
      </main>

      <Footer />
    </div>
  );
};

export default AuthLayout;
