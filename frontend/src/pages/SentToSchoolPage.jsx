import { Link } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";
import { CheckIcon } from "../components/Icons.jsx";
import checkCircleIcon from "../assets/icon-check-circle.svg";

export default function SentToSchoolPage() {
  return (
    <AuthLayout showMark={false}>
      <img
        src={checkCircleIcon}
        alt=""
        aria-hidden="true"
        className="sent-icon"
        width="70"
        height="70"
      />

      <div className="auth-header">
        <h1 className="auth-title">Заявку надіслано</h1>
        <p className="auth-subtitle">
          Ми передали вашу заявку на реєстрацію адміністрації школи.
        </p>
      </div>

      <div className="status-card" role="status">
        <span className="status-badge-icon">
          <CheckIcon size={16} />
        </span>
        <div className="status-card-body">
          <p className="status-card-title">Очікує на розгляд</p>
          <p className="status-card-text">
            Адміністрація перевірить ваші дані перед підтвердженням реєстрації.
          </p>
        </div>
      </div>

      <div className="auth-actions">
        <Link to="/login" className="btn-primary">
          До входу
        </Link>
      </div>
    </AuthLayout>
  );
}
