import { Link, NavLink } from "react-router-dom";
import { FaHouse } from "react-icons/fa6";
import "./Navbar.css";
import BedBaseLogo from "../../assets/logo/BedBaseLogo";

function Navbar() {
  return (
    <nav className="navbar navbar-expand-lg custom-navbar">
      <div className="container">
        <Link className="navbar-brand brand-logo" to="/">
          <BedBaseLogo className="brand-icon" />
          <span className="brand-text">
            <b>Bed</b>Base
          </span>
        </Link>

        <button
          className="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#mainNavbar"
        >
          <span className="navbar-toggler-icon"></span>
        </button>

        <div className="collapse navbar-collapse" id="mainNavbar">
          <ul className="navbar-nav mx-auto">
            <li className="nav-item">
              <a className="nav-link active" href="#home">
                Home
              </a>
            </li>

            <li className="nav-item">
              <a className="nav-link" href="#features">
                Features
              </a>
            </li>

            {/* <li className="nav-item">
              <a className="nav-link" href="#how-it-works">
                How It Works
              </a>
            </li> */}

            <li className="nav-item">
              <a className="nav-link" href="#pricing">
                Pricing
              </a>
            </li>

            <li className="nav-item">
              <a className="nav-link" href="#contact">
                Contact
              </a>
            </li>
          </ul>

          <div className="navbar-auth-buttons">
            <NavLink
              to="/login"
              className={({ isActive }) =>
                `auth-nav-btn ${isActive ? "active" : "inactive"}`
              }
            >
              Login
            </NavLink>

            <NavLink
              to="/register"
              className={({ isActive }) =>
                `auth-nav-btn ${isActive ? "active" : "inactive"}`
              }
            >
              Register
            </NavLink>
          </div>
        </div>
      </div>
    </nav>
  );
}

export default Navbar;
