
import {
  FaHouse,
  FaEnvelope,
  FaPhone,
  FaLocationDot,
  FaFacebook,
  FaInstagram,
  FaLinkedin
} from "react-icons/fa6";

import "./Footer.css";

function Footer() {
  return (
    <footer className="main-footer" id="contact">
      <div className="container">
        <div className="row gy-4">

          {/* Company */}
          <div className="col-lg-4 col-md-6">
            <div className="footer-brand">
              <FaHouse />
              <span>PG Management Application</span>
            </div>

            <p className="footer-description">
              Simplifying PG management with smarter
              property management, resident tracking,
              and seamless rent collection.
            </p>

            <div className="footer-socials">
              <a href="#" aria-label="Facebook"><FaFacebook /></a>
              <a href="#" aria-label="Instagram"><FaInstagram /></a>
              <a href="#" aria-label="LinkedIn"><FaLinkedin /></a>
            </div>
          </div>

          {/* Quick Links */}
          <div className="col-lg-2 col-md-6">
            <h5>Quick Links</h5>
            <ul>
              <li><a href="#home">Home</a></li>
              <li><a href="#features">Features</a></li>
              <li><a href="#how-it-works">How It Works</a></li>
              <li><a href="#contact">Contact</a></li>
            </ul>
          </div>

          {/* Services */}
          <div className="col-lg-3 col-md-6">
            <h5>Our Services</h5>
            <ul>
              <li><a href="#features">Property Management</a></li>
              <li><a href="#features">Resident Management</a></li>
              <li><a href="#features">Rent Collection</a></li>
              <li><a href="#features">Reports & Analytics</a></li>
            </ul>
          </div>

          {/* Contact */}
          <div className="col-lg-3 col-md-6">
            <h5>Contact Us</h5>

            <div className="footer-contact">
              <FaEnvelope />
              <span>support@pgmanagement.com</span>
            </div>

            <div className="footer-contact">
              <FaPhone />
              <span>+91 XXXXX XXXXX</span>
            </div>

            <div className="footer-contact">
              <FaLocationDot />
              <span>Bengaluru, India</span>
            </div>
          </div>

        </div>

        <div className="footer-bottom">
          <p>
            © {new Date().getFullYear()} PG Management
            Application. All rights reserved.
          </p>

          <div>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms & Conditions</a>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
