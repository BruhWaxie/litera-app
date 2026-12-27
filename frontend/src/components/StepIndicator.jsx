export default function StepIndicator({ step = 1, total = 2 }) {
  return (
    <div className="step-indicator" aria-label={`Крок ${step} із ${total}`}>
      <span className="step-label">Крок {step} із {total}</span>
      <div className="step-bars" aria-hidden="true">
        {Array.from({ length: total }, (_, idx) => (
          <span
            key={idx}
            className={`step-bar${idx < step ? " step-bar--active" : ""}`}
          />
        ))}
      </div>
    </div>
  );
}
