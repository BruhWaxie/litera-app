import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import GlassSurface from "../components/GlassSurface/GlassSurface.jsx";
import { ChevronRightIcon, HeartIcon } from "../components/Icons.jsx";
import { useAuth } from "../context/AuthContext.jsx";

import bannerImg from "../assets/home-banner.webp";
import newsVechornytsi from "../assets/news-vechornytsi.webp";
import newsMovieNight from "../assets/news-movie-night.webp";
import recentTestImg from "../assets/recent-test.webp";
import recentTextbookImg from "../assets/recent-textbook.webp";
import navHomeIcon from "../assets/nav-home.svg";
import navMaterialsIcon from "../assets/nav-materials.svg";
import navCheckIcon from "../assets/nav-check.svg";
import navProfileIcon from "../assets/nav-profile.svg";

const PREVIEW_NEWS = [
  {
    id: "vechornytsi",
    title: "Вечорниці",
    subtitle: "Шкільна подія · Львів",
    image: newsVechornytsi,
  },
  {
    id: "movie-night",
    title: "Кіновечір",
    subtitle: "Шкільна спільнота",
    image: newsMovieNight,
  },
];

const PREVIEW_RECENT = [
  {
    id: "synonimy",
    type: "Контрольна робота",
    title: "Українська мова. 10 клас. Синоніми.",
    image: recentTestImg,
  },
  {
    id: "avramenko",
    type: "Підручник",
    title: "Українська література. 10 клас. О. Авраменко",
    image: recentTextbookImg,
  },
];

function getInitials(user) {
  const source =
    [user?.first_name, user?.last_name].filter(Boolean).join(" ") ||
    user?.full_name ||
    user?.email ||
    "L";
  const parts = source.trim().split(/\s+/).filter(Boolean);
  return parts
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

export default function HomePage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [likedIds, setLikedIds] = useState([]);
  const [menuOpen, setMenuOpen] = useState(false);
  const [isSideNav, setIsSideNav] = useState(() =>
    typeof window !== "undefined" ? window.matchMedia("(min-width: 768px)").matches : false
  );
  const menuWrapRef = useRef(null);

  const firstName =
    user?.first_name ||
    user?.full_name?.split(" ")[1] ||
    user?.full_name?.split(" ")[0] ||
    "користувачу";

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 768px)");
    const update = (e) => setIsSideNav(e.matches);
    setIsSideNav(mq.matches);
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (!menuOpen) return undefined;

    const handleClickOutside = (event) => {
      if (menuWrapRef.current && !menuWrapRef.current.contains(event.target)) {
        setMenuOpen(false);
      }
    };
    const handleKeyDown = (event) => {
      if (event.key === "Escape") setMenuOpen(false);
    };

    document.addEventListener("pointerdown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen]);

  function toggleLike(id) {
    setLikedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleLogout() {
    setMenuOpen(false);
    await logout();
    navigate("/", { replace: true });
  }

  return (
    <div className="home-page">
      <div className="ambient-glow" aria-hidden="true" />

      <main className="home-container motion-screen motion-stagger">
        <header className="home-header">
          <div className="home-greeting-wrap">
            <h1 className="home-greeting">Привіт, {firstName}!</h1>
          </div>

          <div className="profile-menu-wrap" ref={menuWrapRef}>
            <button
              type="button"
              className="home-avatar"
              aria-label={user?.full_name || "Меню профілю"}
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((prev) => !prev)}
            >
              {user?.avatar_url ? (
                <img src={user.avatar_url} alt={user.full_name || ""} draggable="false" />
              ) : (
                <span aria-hidden="true">{getInitials(user)}</span>
              )}
            </button>

            {menuOpen && (
              <div className="profile-dropdown" role="menu" aria-label="Меню профілю">
                <div className="profile-dropdown-header">
                  <span className="profile-dropdown-name">{user?.full_name || firstName}</span>
                  <span className="profile-dropdown-email">{user?.email}</span>
                </div>

                <div className="profile-dropdown-divider" aria-hidden="true" />

                <button
                  type="button"
                  className="profile-dropdown-item profile-dropdown-item--disabled"
                  role="menuitem"
                  disabled
                  title="Буде доступно у наступних спринтах"
                >
                  Налаштування профілю
                </button>

                {user?.is_staff && (
                  <a
                    href="/admin/"
                    className="profile-dropdown-item"
                    role="menuitem"
                    onClick={() => setMenuOpen(false)}
                  >
                    Панель адміністратора
                  </a>
                )}

                <button
                  type="button"
                  className="profile-dropdown-item profile-dropdown-item--danger"
                  role="menuitem"
                  onClick={handleLogout}
                >
                  Вийти
                </button>
              </div>
            )}
          </div>
        </header>

        <section className="home-banner" aria-label="Думка дня">
          <img
            src={bannerImg}
            alt=""
            className="home-banner-img"
            fetchPriority="high"
            draggable="false"
          />
          <div className="home-banner-scrim" aria-hidden="true" />
          <h2 className="home-banner-title">Думка дня</h2>
          <p className="home-banner-text">
            Кожен новий урок — це крок до впевненого майбутнього та нових відкриттів.
          </p>
        </section>

        <section id="news" className="home-section" aria-labelledby="news-heading">
          <div className="home-section-header">
            <a id="news-heading" href="#news" className="home-section-title">
              <span>Новини</span>
              <span className="home-section-arrow" aria-hidden="true">
                <ChevronRightIcon />
              </span>
            </a>
          </div>

          <div className="news-strip">
            {PREVIEW_NEWS.map((item) => {
              const liked = likedIds.includes(item.id);
              return (
                <article key={item.id} className="news-card">
                  <img
                    src={item.image}
                    alt={item.title}
                    className="news-card-img"
                    loading="lazy"
                    draggable="false"
                  />
                  <div className="news-card-gradient" aria-hidden="true" />

                  <div className="news-heart-wrap">
                    <GlassSurface
                      width={35}
                      height={35}
                      borderRadius={18}
                      refraction={0.5}
                      depth={12}
                      frost={16}
                      tint="#1D1D1D"
                      tintOpacity={0.28}
                      adaptive={false}
                      interactive={true}
                      intro={false}
                    >
                      <button
                        type="button"
                        className="news-heart-btn"
                        aria-pressed={liked}
                        aria-label={
                          liked
                            ? `Прибрати «${item.title}» зі збережених`
                            : `Зберегти «${item.title}»`
                        }
                        onClick={() => toggleLike(item.id)}
                      >
                        <HeartIcon filled={liked} />
                      </button>
                    </GlassSurface>
                  </div>

                  <div className="news-card-caption">
                    <h3 className="news-card-title">{item.title}</h3>
                    <p className="news-card-sub">{item.subtitle}</p>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        <section id="recent" className="home-section" aria-labelledby="recent-heading">
          <div className="home-section-header">
            <a id="recent-heading" href="#recent" className="home-section-title">
              <span>Ви недавно шукали</span>
              <span className="home-section-arrow" aria-hidden="true">
                <ChevronRightIcon />
              </span>
            </a>
          </div>

          <div className="recent-strip">
            {PREVIEW_RECENT.map((item) => (
              <article key={item.id} className="recent-card">
                <img
                  src={item.image}
                  alt=""
                  className="recent-card-img"
                  loading="lazy"
                  draggable="false"
                />
                <div className="recent-card-body">
                  <span className="recent-card-type">{item.type}</span>
                  <h3 className="recent-card-title">{item.title}</h3>
                </div>
              </article>
            ))}
          </div>
        </section>
      </main>

      <div className="floating-nav-wrap">
        <GlassSurface
          width={isSideNav ? 82 : "min(calc(100vw - 32px), 440px)"}
          height={isSideNav ? 296 : 64}
          borderRadius={isSideNav ? 36 : 999}
          refraction={0.8}
          depth={20}
          dispersion={0.5}
          frost={10}
          lightAngle={-45}
          tint="#FFFFFF"
          tintOpacity={0.5}
          adaptive={false}
          interactive={true}
          intro={false}
          className="floating-nav-glass"
        >
          <nav className="floating-nav" aria-label="Головна навігація">
            <button type="button" className="nav-item" aria-current="page">
              <img
                src={navHomeIcon}
                alt=""
                className="nav-item-icon"
                aria-hidden="true"
                draggable="false"
              />
              <span className="nav-item-label">Домівка</span>
            </button>

            <button
              type="button"
              className="nav-item nav-item--disabled"
              aria-disabled="true"
              disabled
              title="Буде доступно у наступних спринтах"
            >
              <img
                src={navMaterialsIcon}
                alt=""
                className="nav-item-icon"
                aria-hidden="true"
                draggable="false"
              />
              <span className="nav-item-label">Матеріали</span>
            </button>

            <button
              type="button"
              className="nav-item nav-item--disabled"
              aria-disabled="true"
              disabled
              title="Буде доступно у наступних спринтах"
            >
              <img
                src={navCheckIcon}
                alt=""
                className="nav-item-icon"
                aria-hidden="true"
                draggable="false"
              />
              <span className="nav-item-label">Перевірка</span>
            </button>

            <button
              type="button"
              className="nav-item nav-item--disabled"
              aria-disabled="true"
              disabled
              title="Буде доступно у наступних спринтах"
            >
              <img
                src={navProfileIcon}
                alt=""
                className="nav-item-icon"
                aria-hidden="true"
                draggable="false"
              />
              <span className="nav-item-label">Профіль</span>
            </button>
          </nav>
        </GlassSurface>
      </div>
    </div>
  );
}
