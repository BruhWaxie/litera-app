export default function AuthLayout({ children, showMark = true, title, subtitle }) {
  return (
    <main className="auth-page">
      <div className="ambient-glow" aria-hidden="true" />
      <section className="auth-card motion-screen motion-stagger">
        <header className="auth-header">
          {showMark && <span className="lambda-mark auth-logo-mark" aria-hidden="true" />}
          {title && <h1 className="auth-title">{title}</h1>}
          {subtitle && <p className="auth-subtitle">{subtitle}</p>}
        </header>
        {children}
      </section>
    </main>
  );
}
