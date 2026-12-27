import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";
import StepIndicator from "../components/StepIndicator.jsx";
import { AlertIcon } from "../components/Icons.jsx";
import PasswordToggleButton from "../components/PasswordToggleButton.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function RegisterPage() {
  const navigate = useNavigate();
  const { regDraft, setRegDraft, regFieldErrors, setRegFieldErrors } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [attemptedSubmit, setAttemptedSubmit] = useState(false);

  const serverBanner =
    regFieldErrors.general ||
    (Object.keys(regFieldErrors).length > 0
      ? "Перевірте та заповніть усі обов’язкові поля перед продовженням."
      : "");

  function updateField(name, value) {
    setRegDraft((prev) => ({ ...prev, [name]: value }));
    if (regFieldErrors[name] || regFieldErrors.general) {
      setRegFieldErrors((prev) => {
        const next = { ...prev };
        delete next[name];
        delete next.general;
        return next;
      });
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    setAttemptedSubmit(true);

    const nextErrors = {};
    const emailValue = regDraft.email.trim();
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!regDraft.last_name.trim()) {
      nextErrors.last_name = "Вкажіть прізвище.";
    }
    if (!regDraft.first_name.trim()) {
      nextErrors.first_name = "Вкажіть ім’я.";
    }
    if (!emailValue) {
      nextErrors.email = "Вкажіть електронну пошту.";
    } else if (!emailPattern.test(emailValue)) {
      nextErrors.email = "Вкажіть коректну електронну пошту (наприклад, name@example.com).";
    }
    if (!regDraft.password) {
      nextErrors.password = "Введіть пароль (щонайменше 8 символів).";
    } else if (regDraft.password.length < 8) {
      nextErrors.password = "Пароль має містити щонайменше 8 символів.";
    }

    if (Object.keys(nextErrors).length > 0) {
      setRegFieldErrors(nextErrors);
      return;
    }

    setRegFieldErrors({});
    navigate(regDraft.role === "TEACHER" ? "/register/teacher" : "/register/student");
  }

  return (
    <AuthLayout
      title="Реєстрація"
      subtitle="Створіть обліковий запис у Litéra."
    >
      {serverBanner && (
        <div className="status-card status-card--error" role="alert">
          <span className="status-badge-icon">
            <AlertIcon size={16} />
          </span>
          <div className="status-card-body">
            <p className="status-card-text">{serverBanner}</p>
          </div>
        </div>
      )}

      <form className="auth-form motion-stagger" onSubmit={handleSubmit} noValidate>
        <StepIndicator step={1} total={2} />

        <fieldset className="role-fieldset">
          <legend className="role-legend">Роль</legend>
          <div className="role-options">
            <label className="role-option">
              <input
                type="radio"
                name="role"
                value="STUDENT"
                className="visually-hidden-input"
                checked={regDraft.role === "STUDENT"}
                onChange={() => updateField("role", "STUDENT")}
              />
              <span className="radio-visual" aria-hidden="true" />
              <span>Учень</span>
            </label>

            <label className="role-option">
              <input
                type="radio"
                name="role"
                value="TEACHER"
                className="visually-hidden-input"
                checked={regDraft.role === "TEACHER"}
                onChange={() => updateField("role", "TEACHER")}
              />
              <span className="radio-visual" aria-hidden="true" />
              <span>Вчитель</span>
            </label>
          </div>
        </fieldset>

        <div className="field-group">
          <div className={`field-box${regFieldErrors.last_name ? " field-box--error" : ""}`}>
            <label htmlFor="reg-last-name" className="field-label">
              Прізвище
            </label>
            <input
              id="reg-last-name"
              name="last_name"
              type="text"
              className="field-input"
              placeholder="Наприклад, Коваленко"
              autoComplete="family-name"
              enterKeyHint="next"
              aria-invalid={regFieldErrors.last_name ? "true" : "false"}
              value={regDraft.last_name}
              onChange={(e) => updateField("last_name", e.target.value)}
            />
          </div>
          {regFieldErrors.last_name && (
            <span className="field-error" role="alert">
              {regFieldErrors.last_name}
            </span>
          )}
        </div>

        <div className="field-group">
          <div className={`field-box${regFieldErrors.first_name ? " field-box--error" : ""}`}>
            <label htmlFor="reg-first-name" className="field-label">
              Ім’я
            </label>
            <input
              id="reg-first-name"
              name="first_name"
              type="text"
              className="field-input"
              placeholder="Наприклад, Олена"
              autoComplete="given-name"
              enterKeyHint="next"
              aria-invalid={regFieldErrors.first_name ? "true" : "false"}
              value={regDraft.first_name}
              onChange={(e) => updateField("first_name", e.target.value)}
            />
          </div>
          {regFieldErrors.first_name && (
            <span className="field-error" role="alert">
              {regFieldErrors.first_name}
            </span>
          )}
        </div>

        <div className="field-group">
          <div className="field-box">
            <label htmlFor="reg-patronymic" className="field-label">
              По-батькові
            </label>
            <input
              id="reg-patronymic"
              name="patronymic"
              type="text"
              className="field-input"
              placeholder="Наприклад, Ігорівна"
              autoComplete="additional-name"
              enterKeyHint="next"
              value={regDraft.patronymic}
              onChange={(e) => updateField("patronymic", e.target.value)}
            />
          </div>
        </div>

        <div className="field-group">
          <div className={`field-box${regFieldErrors.email ? " field-box--error" : ""}`}>
            <label htmlFor="reg-email" className="field-label">
              Електронна пошта
            </label>
            <input
              id="reg-email"
              name="email"
              type="email"
              className="field-input"
              placeholder="name@example.com"
              autoComplete="username"
              spellCheck="false"
              enterKeyHint="next"
              aria-invalid={regFieldErrors.email ? "true" : "false"}
              value={regDraft.email}
              onChange={(e) => updateField("email", e.target.value)}
            />
          </div>
          {regFieldErrors.email && (
            <span className="field-error" role="alert">
              {regFieldErrors.email}
            </span>
          )}
        </div>

        <div className="field-group">
          <div className={`field-box field-box--row${regFieldErrors.password ? " field-box--error" : ""}`}>
            <div className="field-box-inner">
              <label htmlFor="reg-password" className="field-label">
                Пароль
              </label>
              <input
                id="reg-password"
                name="password"
                type={showPassword ? "text" : "password"}
                className="field-input"
                placeholder="Введіть пароль"
                autoComplete="new-password"
                enterKeyHint="done"
                aria-invalid={regFieldErrors.password ? "true" : "false"}
                value={regDraft.password}
                onChange={(e) => updateField("password", e.target.value)}
              />
            </div>
            <PasswordToggleButton
              visible={showPassword}
              onToggle={() => setShowPassword((prev) => !prev)}
            />
          </div>
          {attemptedSubmit && regFieldErrors.password && (
            <span className="field-error" role="alert">
              {regFieldErrors.password}
            </span>
          )}
        </div>

        <div className="auth-actions">
          <button type="submit" className="btn-primary">
            Продовжити
          </button>

          <p className="auth-switch">
            <span>Вже є обліковий запис?</span>
            <Link to="/login" className="auth-link">
              Увійти
            </Link>
          </p>
        </div>
      </form>
    </AuthLayout>
  );
}
