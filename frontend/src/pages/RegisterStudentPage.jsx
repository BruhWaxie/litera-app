import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";
import StepIndicator from "../components/StepIndicator.jsx";
import { AlertIcon } from "../components/Icons.jsx";
import { registerStudent } from "../api/auth.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function RegisterStudentPage() {
  const navigate = useNavigate();
  const { regDraft, clearRegDraft, setRegFieldErrors } = useAuth();

  const [grade, setGrade] = useState("");
  const [classLetter, setClassLetter] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});
  const [generalError, setGeneralError] = useState("");
  const submittedRef = useRef(false);

  useEffect(() => {
    if (submittedRef.current) return;
    if (
      regDraft.role !== "STUDENT" ||
      !regDraft.first_name ||
      !regDraft.last_name ||
      !regDraft.email ||
      !regDraft.password
    ) {
      navigate("/register", { replace: true });
    }
  }, [regDraft, navigate]);

  async function handleSubmit(event) {
    event.preventDefault();
    setErrors({});
    setGeneralError("");
    setSubmitting(true);

    try {
      await registerStudent({
        first_name: regDraft.first_name.trim(),
        last_name: regDraft.last_name.trim(),
        patronymic: regDraft.patronymic.trim(),
        email: regDraft.email.trim(),
        password: regDraft.password,
        grade: Number(grade),
        classLetter: classLetter.trim().toUpperCase(),
      });
      submittedRef.current = true;
      navigate("/register/sent", { replace: true });
      clearRegDraft();
    } catch (err) {
      const apiErrors = err.errors || {};
      const step1Keys = ["first_name", "last_name", "email", "password"];
      if (step1Keys.some((key) => apiErrors[key])) {
        setRegFieldErrors({ ...apiErrors, general: err.message });
        navigate("/register");
        return;
      }
      setErrors(apiErrors);
      setGeneralError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Дані учня"
      subtitle="Вкажіть свій клас і літеру класу."
    >
      {generalError && (
        <div className="status-card status-card--error" role="alert">
          <span className="status-badge-icon">
            <AlertIcon size={16} />
          </span>
          <div className="status-card-body">
            <p className="status-card-text">{generalError}</p>
          </div>
        </div>
      )}

      <form className="auth-form motion-stagger" onSubmit={handleSubmit}>
        <StepIndicator step={2} total={2} />

        <div className="field-group">
          <div className={`field-box${errors.grade ? " field-box--error" : ""}`}>
            <label htmlFor="student-grade" className="field-label">
              Клас
            </label>
            <input
              id="student-grade"
              name="grade"
              type="number"
              inputMode="numeric"
              min={1}
              max={11}
              className="field-input"
              placeholder="Наприклад, 7"
              enterKeyHint="next"
              required
              value={grade}
              onChange={(e) => setGrade(e.target.value)}
            />
          </div>
          {errors.grade && (
            <span className="field-error" role="alert">
              {errors.grade}
            </span>
          )}
        </div>

        <div className="field-group">
          <div className={`field-box${errors.classLetter ? " field-box--error" : ""}`}>
            <label htmlFor="student-letter" className="field-label">
              Літера класу
            </label>
            <input
              id="student-letter"
              name="classLetter"
              type="text"
              maxLength={10}
              className="field-input"
              placeholder="Наприклад, А"
              enterKeyHint="done"
              required
              value={classLetter}
              onChange={(e) => setClassLetter(e.target.value)}
            />
          </div>
          {errors.classLetter && (
            <span className="field-error" role="alert">
              {errors.classLetter}
            </span>
          )}
        </div>

        <div className="auth-actions">
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting && <span className="btn-spinner" aria-hidden="true" />}
            <span>{submitting ? "Надсилання…" : "Створити обліковий запис"}</span>
          </button>

          <button
            type="button"
            className="back-link"
            onClick={() => navigate("/register")}
          >
            Назад
          </button>
        </div>
      </form>
    </AuthLayout>
  );
}
