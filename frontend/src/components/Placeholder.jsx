export default function Placeholder({ title, subtitle, phase = 'Phase 2' }) {
  return (
    <div className="page-wrapper">
      <div className="main-content container-narrow py-5">
        <div className="card-surface p-5 text-center">
          <h1 className="section-title mb-2">{title}</h1>
          <p className="section-subtitle mb-3">{subtitle}</p>
          <span className="badge-status badge-upcoming">Scheduled for {phase}</span>
        </div>
      </div>
    </div>
  );
}
