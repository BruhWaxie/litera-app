import { useNavigate } from "react-router-dom";
import GlassSurface from "../components/GlassSurface/GlassSurface.jsx";
import salyIllustration from "../assets/saly-13.webp";

export default function WelcomePage() {
  const navigate = useNavigate();

  return (
    <main className="welcome-page">
      <div className="welcome-inner motion-screen">
        <div className="welcome-wordmark-wrap">
          <img
            src="/logos/litera-logo.svg"
            alt="Litéra"
            className="welcome-wordmark"
            width="122"
            height="35"
          />
        </div>

        <div className="welcome-visual" aria-hidden="true">
          <span className="lambda-mark welcome-lambda-bg" />
          <img
            src={salyIllustration}
            alt=""
            className="welcome-illustration"
            width="440"
            height="440"
            fetchPriority="high"
          />
        </div>

        <div className="welcome-copy motion-stagger">
          <img
            src="/logos/litera-logo.svg"
            alt="Litéra"
            className="welcome-desktop-logo"
            width="168"
            height="49"
          />
          <h1 className="welcome-title">Вітаємо!</h1>
          <p className="welcome-subtitle">
            Єдиний цифровий простір для учнів та вчителів: зручний вхід,
            підтвердження облікового запису школою та швидкий доступ до навчання.
          </p>

          <GlassSurface
            width="100%"
            height={56}
            borderRadius={28}
            refraction={0.8}
            depth={20}
            dispersion={0.5}
            frost={6}
            lightAngle={-45}
            tint="#76C0EC"
            tintOpacity={0.78}
            adaptive={false}
            intro={false}
            className="welcome-cta-glass"
          >
            <button
              type="button"
              className="welcome-cta-button"
              onClick={() => navigate("/login")}
            >
              Розпочати
            </button>
          </GlassSurface>
        </div>
      </div>
    </main>
  );
}
