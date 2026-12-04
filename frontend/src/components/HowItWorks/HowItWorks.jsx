
import {
  FaUserPlus,
  FaBuilding,
  FaWallet,
  FaArrowRight
} from "react-icons/fa6";

import "./HowItWorks.css";

function HowItWorks() {

  const steps = [
    {
      number: "01",
      title: "Register",
      description:
        "Create your account as an Owner or Resident.",
      icon: <FaUserPlus />
    },
    {
      number: "02",
      title: "Set Up",
      description:
        "Add your PG, rooms, and resident details.",
      icon: <FaBuilding />
    },
    {
      number: "03",
      title: "Manage",
      description:
        "Collect rent, track payments, and view reports.",
      icon: <FaWallet />
    }
  ];

  return (
    <section className="how-section" id="how-it-works">

      <div className="container">

        <div className="how-heading">

          <span>HOW IT WORKS</span>

          <h2>Get Started in 3 Simple Steps</h2>

          <p>
            Set up, manage, and run your PG operations
            with ease.
          </p>

        </div>

        <div className="row align-items-start">

          {steps.map((step, index) => (

            <div className="col-lg-4" key={step.number}>

              <div className="how-step">

                <div className="how-icon">
                  {step.icon}
                </div>

                <div className="how-step-number">
                  {step.number}
                </div>

                <h3>{step.title}</h3>

                <p>{step.description}</p>

                {index !== 2 && (
                  <FaArrowRight className="step-arrow" />
                )}

              </div>

            </div>

          ))}

        </div>

      </div>

    </section>
  );
}

export default HowItWorks;
