import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";
import { AlertIcon, CheckIcon } from "../components/Icons.jsx";
import PasswordToggleButton from "../components/PasswordToggleButton.jsx";
import { loginUser } from "../api/auth.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function LoginPage() {
  const navigate = useNavigate();
  const { setUser } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null); // { type: "error" | "pending", message }

  async function handleSubmit(event) {
    event.preventDefault();
    setFeedback(null);
    setSubmitting(true);

    try {
      const data = await loginUser({ email: email.trim(), password });
      setUser(data.user);
      navigate("/home", { replace: true });
    } catch (err) {
      if (err.code === "pending_approval") {
        setFeedback({ type: "pending", message: err.message });
      } else if (err.code === "account_rejected") {
        setFeedback({ type: "rejected", message: err.message });
      } else {
        setFeedback({
          type: "error",
          message: err.message || "Невірна електронна пошта або пароль.",
        });
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Обліковий запис"
      subtitle="Увійдіть, щоб продовжити користуватися Litéra."
    >
      {feedback?.type === "pending" && (
        <div className="status-card" role="status" aria-live="polite">
          <span className="status-badge-icon">
            <CheckIcon size={16} />
          </span>
          <div className="status-card-body">
            <p className="status-card-title">Очікує на розгляд</p>
            <p className="status-card-text">{feedback.message}</p>
          </div>
        </div>
      )}

      {(feedback?.type === "error" || feedback?.type === "rejected") && (
        <div className="status-card status-card--error" role="alert">
          <span className="status-badge-icon">
            <AlertIcon size={16} />
          </span>
          <div className="status-card-body">
            <p className="status-card-title">
              {feedback.type === "rejected" ? "Заявку відхилено" : "Не вдалося увійти"}
            </p>
            <p className="status-card-text">{feedback.message}</p>
          </div>
        </div>
      )}

      <form className="auth-form motion-stagger" onSubmit={handleSubmit}>
        <div className="field-group">
          <div className="field-box">
            <label htmlFor="login-email" className="field-label">
              Електронна пошта
            </label>
            <input
              id="login-email"
              name="email"
              type="email"
              className="field-input"
              placeholder="name@example.com"
              autoComplete="username"
              spellCheck="false"
              enterKeyHint="next"
              required
              data-error="login-email-error"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <span id="login-email-error" className="field-error field-error--deferred">
            Вкажіть коректну електронну пошту.
          </span>
        </div>

        <div className="field-group">
          <div className="field-box field-box--row">
            <div className="field-box-inner">
              <label htmlFor="login-password" className="field-label">
                Пароль
              </label>
              <input
                id="login-password"
                name="password"
                type={showPassword ? "text" : "password"}
                className="field-input"
                placeholder="Введіть пароль"
                autoComplete="current-password"
                enterKeyHint="done"
                required
                data-error="login-password-error"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            <PasswordToggleButton
              visible={showPassword}
              onToggle={() => setShowPassword((prev) => !prev)}
            />
          </div>
          <span id="login-password-error" className="field-error field-error--deferred">
            Введіть пароль.
          </span>
        </div>

        <div className="auth-actions">
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting && <span className="btn-spinner" aria-hidden="true" />}
            <span>{submitting ? "Вхід…" : "Увійти"}</span>
          </button>

          <p className="auth-switch">
            <span>Немає облікового запису?</span>
            <Link to="/register" className="auth-link">
              Створити
            </Link>
          </p>
        </div>
      </form>
    </AuthLayout>
  );
}
