export default function Logo() {
  return (
    <div className="brand" aria-label="BriefReady" role="img">
      <svg aria-hidden="true" viewBox="0 0 46 50">
        <path
          fill="var(--cyan)"
          d="M6 1H27C43 1 48 18 37 24C51 31 45 49 30 49H6Q1 49 1 43V7Q1 1 6 1"
        />
        <path
          d="M11 14H30M11 25H25M11 36H22"
          stroke="#05090b"
          strokeWidth="5"
          strokeLinecap="round"
        />
        <circle cx="34" cy="36" r="4.4" fill="var(--red)" />
      </svg>
      Brief<b>Ready</b>
    </div>
  );
}
