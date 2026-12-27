import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";
import StepIndicator from "../components/StepIndicator.jsx";
import { AlertIcon, CheckIcon } from "../components/Icons.jsx";
import { getSubjects, registerTeacher } from "../api/auth.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function RegisterTeacherPage() {
  const navigate = useNavigate();
  const { regDraft, clearRegDraft, setRegFieldErrors } = useAuth();

  const [subjects, setSubjects] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loadingSubjects, setLoadingSubjects] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const submittedRef = useRef(false);

  useEffect(() => {
    if (submittedRef.current) return;
    if (
      regDraft.role !== "TEACHER" ||
      !regDraft.first_name ||
      !regDraft.last_name ||
      !regDraft.email ||
      !regDraft.password
    ) {
      navigate("/register", { replace: true });
      return;
    }

    let cancelled = false;
    getSubjects()
      .then((data) => {
        if (!cancelled) setSubjects(data.subjects || []);
      })
      .catch(() => {
        if (!cancelled) setError("Не вдалося завантажити список предметів.");
      })
      .finally(() => {
        if (!cancelled) setLoadingSubjects(false);
      });

    return () => {
      cancelled = true;
    };
  }, [regDraft, navigate]);

  function toggleSubject(id) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
    if (error) setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (selectedIds.length === 0) {
      setError("Оберіть принаймні один предмет.");
      return;
    }

    setError("");
    setSubmitting(true);
    try {
      await registerTeacher({
        first_name: regDraft.first_name.trim(),
        last_name: regDraft.last_name.trim(),
        patronymic: regDraft.patronymic.trim(),
        email: regDraft.email.trim(),
        password: regDraft.password,
        subject_ids: selectedIds,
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
      setError(apiErrors.subject_ids || err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Дані вчителя"
      subtitle="Оберіть предмети, які викладаєте."
    >
      {error && (
        <div className="status-card status-card--error" role="alert">
          <span className="status-badge-icon">
            <AlertIcon size={16} />
          </span>
          <div className="status-card-body">
            <p className="status-card-text">{error}</p>
          </div>
        </div>
      )}

      <form className="auth-form motion-stagger" onSubmit={handleSubmit}>
        <StepIndicator step={2} total={2} />

        <div className="subjects-header">
          <span className="subjects-title">Предмети</span>
          <span className="subjects-hint">Можна обрати кілька предметів.</span>
        </div>

        {loadingSubjects ? (
          <p className="subjects-hint">Завантаження предметів…</p>
        ) : (
          <div className="subjects-grid" role="group" aria-label="Предмети">
            {subjects.map((subject) => (
              <label key={subject.id} className="subject-option">
                <input
                  type="checkbox"
                  name="subjects"
                  value={subject.id}
                  className="visually-hidden-input"
                  checked={selectedIds.includes(subject.id)}
                  onChange={() => toggleSubject(subject.id)}
                />
                <span className="checkbox-visual" aria-hidden="true">
                  {selectedIds.includes(subject.id) && <CheckIcon size={11} />}
                </span>
                <span>{subject.name}</span>
              </label>
            ))}
          </div>
        )}

        <div className="auth-actions">
          <button
            type="submit"
            className="btn-primary"
            disabled={submitting || loadingSubjects}
          >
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
