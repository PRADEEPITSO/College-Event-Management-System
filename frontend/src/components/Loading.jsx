import { Loader2 } from 'lucide-react';

export default function Loading({ text = 'Loading...' }) {
  return (
    <div className="d-flex flex-column align-items-center justify-content-center gap-3" style={{ minHeight: '45vh', color: 'var(--primary)' }}>
      <Loader2 size={34} className="spin" />
      <span style={{ fontWeight: 600, color: 'var(--muted)' }}>{text}</span>
    </div>
  );
}
