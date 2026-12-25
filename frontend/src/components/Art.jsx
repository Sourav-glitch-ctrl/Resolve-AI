import React, { useEffect, useId, useState } from "react";

const ORBIT_PATH =
  "M 6 32 A 26 10.5 0 0 0 58 32 A 26 10.5 0 0 0 6 32 Z";

function useReducedMotion() {
  const [reduced, setReduced] = useState(() =>
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = (e) => setReduced(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return reduced;
}

export function Orb({ size = 100, spinning = false }) {
  const uid = useId().replace(/:/g, "");
  const reducedMotion = useReducedMotion();
  const sphereId = `orb-sphere-${uid}`;
  const ringId = `orb-ring-${uid}`;
  const clipBackId = `orb-clip-back-${uid}`;
  const clipFrontId = `orb-clip-front-${uid}`;
  const dur = spinning ? "1.6s" : "5.6s";

  return (
    <svg
      className={spinning ? "orb orb-spinning" : "orb"}
      aria-hidden="true"
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ width: size, height: size }}
    >
      <defs>
        <radialGradient id={sphereId} cx="35%" cy="30%" r="72%">
          <stop offset="0%" style={{ stopColor: "var(--orb-core-1)" }} />
          <stop offset="28%" style={{ stopColor: "var(--orb-core-2)" }} />
          <stop offset="68%" style={{ stopColor: "var(--orb-core-3)" }} />
          <stop offset="100%" style={{ stopColor: "var(--orb-core-4)" }} />
        </radialGradient>

        {/* Smoothly rotating color gradient shared by both back & front ring halves */}
        <linearGradient
          id={ringId}
          x1="4"
          y1="32"
          x2="60"
          y2="32"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" style={{ stopColor: "var(--orb-ring-1)" }} />
          <stop offset="42%" style={{ stopColor: "var(--orb-ring-2)" }} />
          <stop offset="78%" style={{ stopColor: "var(--orb-ring-3)" }} />
          <stop offset="100%" style={{ stopColor: "var(--orb-ring-1)" }} />
          {!reducedMotion && (
            <animateTransform
              attributeName="gradientTransform"
              type="rotate"
              from="0 32 32"
              to="360 32 32"
              dur={dur}
              repeatCount="indefinite"
            />
          )}
        </linearGradient>

        <clipPath id={clipBackId}>
          <rect x="0" y="0" width="64" height="32.2" />
        </clipPath>

        <clipPath id={clipFrontId}>
          <rect x="0" y="31.8" width="64" height="32.2" />
        </clipPath>
      </defs>

      {/* Fixed tilted orbital ring — back half behind the sphere */}
      <g transform="rotate(-24 32 32)">
        <ellipse
          cx="32"
          cy="32"
          rx="26"
          ry="10.5"
          stroke={`url(#${ringId})`}
          strokeWidth="4.4"
          strokeOpacity="0.34"
        />
        <g clipPath={`url(#${clipBackId})`}>
          <path
            className="orb-sheen-outer"
            d={ORBIT_PATH}
            pathLength="100"
            stroke="#FFFFFF"
            strokeWidth="4.4"
            strokeOpacity="0.14"
            strokeLinecap="round"
          />
          <path
            className="orb-sheen-mid"
            d={ORBIT_PATH}
            pathLength="100"
            stroke="#FFFFFF"
            strokeWidth="2.8"
            strokeOpacity="0.18"
            strokeLinecap="round"
          />
        </g>
      </g>

      {/* Stationary core sphere */}
      <g className="orb-core">
        <circle cx="32" cy="32" r="14.5" fill={`url(#${sphereId})`} />
        <ellipse
          cx="27.2"
          cy="26.2"
          rx="4.2"
          ry="2.6"
          transform="rotate(-32 27.2 26.2)"
          fill="#FFFFFF"
          fillOpacity="0.24"
        />
      </g>

      {/* Fixed tilted orbital ring — front half in front of the sphere */}
      <g transform="rotate(-24 32 32)">
        <path
          d="M 6 32 A 26 10.5 0 0 0 58 32"
          stroke={`url(#${ringId})`}
          strokeWidth="4.6"
          strokeLinecap="round"
        />
        <g clipPath={`url(#${clipFrontId})`}>
          <path
            className="orb-sheen-outer"
            d={ORBIT_PATH}
            pathLength="100"
            stroke="#FFFFFF"
            strokeWidth="4.6"
            strokeOpacity="0.2"
            strokeLinecap="round"
          />
          <path
            className="orb-sheen-mid"
            d={ORBIT_PATH}
            pathLength="100"
            stroke="#FFFFFF"
            strokeWidth="3"
            strokeOpacity="0.28"
            strokeLinecap="round"
          />
          <path
            className="orb-sheen-core"
            d={ORBIT_PATH}
            pathLength="100"
            stroke="#FFFFFF"
            strokeWidth="1.7"
            strokeOpacity="0.46"
            strokeLinecap="round"
          />
        </g>
      </g>
    </svg>
  );
}

export function Waves() {
  return (
    <svg
      className="waves"
      aria-hidden="true"
      viewBox="0 0 1200 420"
      preserveAspectRatio="none"
    >
      {Array.from({ length: 64 }, (_, i) => (
        <path
          key={i}
          fill="none"
          stroke="currentColor"
          strokeWidth=".85"
          d={`M-10 ${40 + i * 3} C320 ${490 - i * 5} 660 ${450 + i * 1.8} 1210 ${50 + i * 4}`}
        />
      ))}
    </svg>
  );
}

export function Brand() {
  return (
    <strong className="brand">
      <Orb size={34} />
      Resolve
    </strong>
  );
}

export function GoogleLogo({ size = 18 }) {
  return (
    <svg
      className="provider-logo"
      aria-hidden="true"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      style={{ width: size, height: size }}
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.51h6.47a5.54 5.54 0 0 1-2.4 3.63v3.01h3.86c2.26-2.08 3.56-5.15 3.56-8.88Z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3.01c-1.08.72-2.45 1.15-4.07 1.15-3.13 0-5.78-2.11-6.73-4.96H1.29v3.11A12 12 0 0 0 12 24Z"
      />
      <path
        fill="#FBBC05"
        d="M5.27 14.27a7.2 7.2 0 0 1 0-4.54V6.62H1.29a12 12 0 0 0 0 10.76l3.98-3.11Z"
      />
      <path
        fill="#EA4335"
        d="M12 4.77c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.29 6.62l3.98 3.11c.95-2.85 3.6-4.96 6.73-4.96Z"
      />
    </svg>
  );
}

export function AppleLogo({ size = 18 }) {
  return (
    <svg
      className="provider-logo"
      aria-hidden="true"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      style={{ width: size, height: size }}
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        fill="currentColor"
        d="M17.05 12.54c-.03-2.75 2.25-4.08 2.35-4.15-1.29-1.88-3.28-2.13-3.99-2.16-1.69-.17-3.31 1-4.17 1-.86 0-2.19-.98-3.6-.95-1.85.03-3.56 1.08-4.51 2.74-1.93 3.35-.49 8.31 1.38 11.02.92 1.33 2.01 2.82 3.45 2.77 1.38-.06 1.91-.89 3.58-.89 1.67 0 2.15.89 3.6.86 1.49-.03 2.43-1.35 3.34-2.69 1.05-1.54 1.49-3.03 1.51-3.11-.03-.02-2.91-1.12-2.94-4.44ZM14.33 4.44c.76-.92 1.28-2.2 1.14-3.48-1.1.04-2.44.73-3.23 1.65-.7.81-1.32 2.11-1.16 3.36 1.23.1 2.49-.62 3.25-1.53Z"
      />
    </svg>
  );
}
