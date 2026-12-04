
import Navbar from "../../components/navbar/Navbar";
import HeroSection from "../../components/HeroSection/HeroSection";
import AudienceSection from "../../components/AudienceSection/AudienceSection";
// import HowItWorks from "../../components/HowItWorks/HowItWorks";
import DashboardPreview from "../../components/DashboardPreview/DashboardPreview";
import Footer from "../../components/Footer/Footer";

function Home() {
  return (
    <>
      <Navbar />
      <main>
        <HeroSection />
        <AudienceSection />
        {/* <HowItWorks /> */}
        <DashboardPreview />
      </main>
      <Footer />
    </>
  );
}

export default Home;
