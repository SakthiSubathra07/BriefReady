/** Decorative illustration of source notes layered into one brief. */
export default function BriefIllustration() {
  return (
    <svg
      className="sheets"
      aria-hidden="true"
      viewBox="0 0 350 220"
      fill="none"
    >
      <defs>
        <pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="currentColor" opacity=".24" />
        </pattern>
        <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="var(--paper)" />
          <stop offset="1" stopColor="var(--panel)" />
        </linearGradient>
      </defs>
      <rect y="20" width="350" height="180" fill="url(#dots)" />
      <g stroke="currentColor" strokeWidth="1.4">
        {[2, 1, 0].map((i) => (
          <g
            key={i}
            transform={`translate(66 ${79 + i * 25}) matrix(.96 -.39 .81 .47 0 0)`}
            opacity={1 - i * 0.22}
          >
            <rect width="137" height="155" rx="9" fill="url(#paper)" />
            <rect
              x="17"
              y="18"
              width="45"
              height="9"
              fill="currentColor"
              rx="3"
            />
            <path
              d="M17 42H118 M17 54H95 M17 66H108"
              strokeWidth="4"
              strokeLinecap="round"
              opacity=".6"
            />
            {[0, 1, 2].map((j) => (
              <g key={j} transform={`translate(18 ${90 + j * 18})`}>
                <circle
                  r="4"
                  fill={j === 2 ? "var(--red)" : "currentColor"}
                  stroke="none"
                />
                <path
                  d="M12 0H49"
                  opacity=".7"
                  strokeWidth="4"
                  strokeLinecap="round"
                />
              </g>
            ))}
            {[14, 25, 20, 41].map((h, j) => (
              <rect
                key={j}
                x={79 + 11 * j}
                y={130 - h}
                width="6"
                height={h}
                rx="2"
                fill="currentColor"
              />
            ))}
          </g>
        ))}
        <path
          d="M25 68H51L79 85M273 94L303 74H329M34 162H75L92 151"
          strokeDasharray="3 4"
          opacity=".8"
        />
        <circle cx="25" cy="68" r="3" fill="currentColor" />
        <circle cx="329" cy="74" r="4" fill="var(--red)" stroke="none" />
        <circle cx="34" cy="162" r="3" fill="currentColor" />
      </g>
    </svg>
  );
}
