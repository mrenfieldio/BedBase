
import {
  FaHouse,
  FaUsers,
  FaArrowRight
} from "react-icons/fa6";

import "./AudienceSection.css";

function AudienceSection() {

  const audiences = [
    {
      title: "For PG Owners",
      description:
        "Manage properties, rooms, residents, rent collection and reports effortlessly.",
      icon: <FaHouse />,
      className: "owner-card",
      link: "/register?role=owner"
    },
    {
      title: "For Residents",
      description:
        "View room details, get rent reminders, pay online and track your history.",
      icon: <FaUsers />,
      className: "resident-card",
      link: "/register?role=resident"
    }
  ];

  return (
    <section className="audience-section" id="features">

      <div className="container">

        <div className="row g-4">

          {audiences.map((item, index) => (

            <div className="col-lg-6" key={index}>

              <div className={`audience-card ${item.className}`}>

                <div className="audience-icon">
                  {item.icon}
                </div>

                <div className="audience-content">

                  <h3>{item.title}</h3>

                  <p>{item.description}</p>

                </div>

                <a href={item.link} className="audience-arrow"
                   aria-label={`Explore ${item.title}`}>
                  <FaArrowRight />
                </a>

              </div>

            </div>

          ))}

        </div>

      </div>

    </section>
  );
}

export default AudienceSection;
