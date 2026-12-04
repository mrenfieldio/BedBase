
import {
  FaShieldHalved,
  FaBolt,
  FaChartColumn,
  FaArrowRight,
  FaPlay
} from "react-icons/fa6";

import pgRoom from "../../assets/images/pg-room.png";

import "./HeroSection.css";

function HeroSection() {
  return (
    <section className="hero-section" id="home">

      <div className="container">
        <div className="row align-items-center">

          {/* Left Content */}
          <div className="col-lg-5 hero-content">

            <span className="hero-badge">
              All-in-One PG & Hostel Management
            </span>

            <h1>
              Simplify Your PG
              <br />
              Management
            </h1>

            <p className="hero-description">
              A smart and reliable platform to manage
              properties, residents, rooms, rent, and
              payments — all in one place.
            </p>

            {/* Buttons */}
            <div className="hero-buttons">

              <a href="/register" className="hero-primary-btn">
                Get Started Free
                <FaArrowRight />
              </a>

              <a href="#how-it-works" className="hero-secondary-btn">
                <FaPlay />
                Watch Demo
              </a>

            </div>

            {/* Benefits */}
            <div className="hero-benefits">

              <div>
                <FaShieldHalved />
                <span>Secure & Reliable</span>
              </div>

              <div>
                <FaBolt />
                <span>Save Time</span>
              </div>

              <div>
                <FaChartColumn />
                <span>Better Management</span>
              </div>

            </div>

          </div>

          {/* Right Image */}
          <div className="col-lg-7 hero-image-container">

            <div className="hero-image-wrapper">
              <img
                src={pgRoom}
                alt="Modern PG accommodation interior"
                className="hero-image"
              />
            </div>

          </div>

        </div>
      </div>

    </section>
  );
}

export default HeroSection;
