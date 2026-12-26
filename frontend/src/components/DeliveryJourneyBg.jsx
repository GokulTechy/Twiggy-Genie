import React, { useEffect, useState } from "react";

function clamp(v, min = 0, max = 1) {
  return Math.min(max, Math.max(min, v));
}

function sceneWeight(progress, start, peakStart, peakEnd, end) {
  if (progress <= start || progress >= end) return 0;
  if (progress < peakStart) return (progress - start) / (peakStart - start);
  if (progress > peakEnd) return (end - progress) / (end - peakEnd);
  return 1;
}

/**
 * Scroll-synchronized, dimmed cartoon-style food delivery journey background.
 * Scene 1: Chef cooking -> Scene 2: Pickup -> Scene 3: Bike ride -> Scene 4: Customer delivery.
 * Pure SVG + CSS transforms (zero video bloat, pointer-events-none, prefers-reduced-motion safe).
 */
export function DeliveryJourneyBg({ autoPlay = false, prominent = false }) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (autoPlay) {
      let rafId = 0;
      const start = performance.now();
      const loopDurationMs = 16000;
      const tick = (now) => {
        const next = ((now - start) % loopDurationMs) / loopDurationMs;
        setProgress(next);
        rafId = requestAnimationFrame(tick);
      };
      rafId = requestAnimationFrame(tick);
      return () => cancelAnimationFrame(rafId);
    }

    let rafId = 0;
    const update = () => {
      const doc = document.documentElement;
      const maxScroll = Math.max(1, doc.scrollHeight - window.innerHeight);
      const next = clamp(window.scrollY / maxScroll, 0, 1);
      setProgress(next);
      rafId = 0;
    };
    const onScroll = () => {
      if (!rafId) rafId = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (rafId) cancelAnimationFrame(rafId);
    };
  }, [autoPlay]);

  const s1 = sceneWeight(progress, -0.05, 0.02, 0.22, 0.34);
  const s2 = sceneWeight(progress, 0.22, 0.32, 0.48, 0.6);
  const s3 = sceneWeight(progress, 0.48, 0.58, 0.75, 0.86);
  const s4 = sceneWeight(progress, 0.74, 0.84, 1.0, 1.15);

  const stageLabel =
    progress < 0.28
      ? "Chef cooking"
      : progress < 0.54
      ? "Rider pickup"
      : progress < 0.8
      ? "On the way"
      : "Delivered";

  const bikeX = (progress - 0.5) * 420;
  const roadOffset = -(progress * 1200) % 120;
  const skylineOffset = -(progress * 260);
  const parcelHandX = clamp((progress - 0.26) / 0.22, 0, 1) * 92;
  const doorAngle = clamp((progress - 0.78) / 0.14, 0, 1) * 68;

  return (
    <>
      {/* Fixed dimmed story background behind all interactive content */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#FAF7F2]"
      >
        <svg
          viewBox="0 0 1440 900"
          preserveAspectRatio="xMidYMid slice"
          className={`h-full w-full transition-opacity duration-300 ${prominent ? "opacity-[0.58]" : "opacity-[0.26]"}`}
        >
          <defs>
            <linearGradient id="warmSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#EFE3D3" />
              <stop offset="100%" stopColor="#E5D1BA" />
            </linearGradient>
            <linearGradient id="kitchenGlow" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#F6DFC2" />
              <stop offset="100%" stopColor="#D8B392" />
            </linearGradient>
            <linearGradient id="roadGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#463C36" />
              <stop offset="100%" stopColor="#2F2824" />
            </linearGradient>
          </defs>

          {/* Soft ambient sky backdrop */}
          <rect width="1440" height="900" fill="url(#warmSky)" />

          {/* Ground horizon */}
          <rect y="640" width="1440" height="260" fill="url(#roadGrad)" />
          <line x1="0" y1="640" x2="1440" y2="640" stroke="#C8B49E" strokeWidth="4" />

          {/* ===== SCENE 1: RESTAURANT COOKING ===== */}
          <g style={{ opacity: s1, transition: "opacity 220ms linear" }}>
            <rect x="110" y="210" width="1220" height="430" rx="28" fill="url(#kitchenGlow)" />
            {/* Hanging warm pendant lamps */}
            {[420, 720, 1020].map((lx) => (
              <g key={lx}>
                <line x1={lx} y1="210" x2={lx} y2="300" stroke="#5A4638" strokeWidth="5" />
                <path d={`M${lx - 42},340 Q${lx},285 ${lx + 42},340 Z`} fill="#B84A27" />
                <circle cx={lx} cy="348" r="26" fill="#F8D28A" opacity="0.55" />
              </g>
            ))}

            {/* Kitchen counter */}
            <rect x="220" y="520" width="1000" height="120" rx="14" fill="#6F4E37" />
            <rect x="210" y="505" width="1020" height="24" rx="10" fill="#EADBC8" />

            {/* Chef character */}
            <g transform="translate(520, 355)">
              {/* Body */}
              <rect x="-48" y="68" width="96" height="110" rx="34" fill="#FFFFFF" stroke="#57473B" strokeWidth="3" />
              <path d="M-24,70 L0,115 L24,70" fill="none" stroke="#B84A27" strokeWidth="5" />
              {/* Head */}
              <circle cx="0" cy="30" r="34" fill="#E8B48A" />
              <circle cx="-11" cy="26" r="3.5" fill="#2B211B" />
              <circle cx="11" cy="26" r="3.5" fill="#2B211B" />
              <path d="M-12,42 Q0,52 12,42" fill="none" stroke="#5A3726" strokeWidth="3" strokeLinecap="round" />
              {/* Chef toque hat */}
              <rect x="-32" y="-14" width="64" height="26" rx="6" fill="#FFFFFF" stroke="#57473B" strokeWidth="2.5" />
              <circle cx="-22" cy="-22" r="18" fill="#FFFFFF" />
              <circle cx="0" cy="-30" r="22" fill="#FFFFFF" />
              <circle cx="22" cy="-22" r="18" fill="#FFFFFF" />

              {/* Animated arm + flipping pan */}
              <g className="dj-pan-flip" style={{ transformOrigin: "36px 96px" }}>
                <rect x="34" y="88" width="66" height="18" rx="9" fill="#E8B48A" />
                <line x1="94" y1="96" x2="148" y2="90" stroke="#2F2824" strokeWidth="8" strokeLinecap="round" />
                <ellipse cx="176" cy="92" rx="46" ry="14" fill="#2F2824" />
                <circle cx="164" cy="78" r="7" fill="#D94826" className="dj-toss" />
                <circle cx="184" cy="74" r="6" fill="#E69F00" className="dj-toss-delay" />
                <circle cx="175" cy="68" r="5" fill="#3F7A38" className="dj-toss" />
              </g>
            </g>

            {/* Stove + rising steam */}
            <g transform="translate(690, 445)">
              <rect x="-56" y="45" width="112" height="18" rx="5" fill="#3B312B" />
              <path d="M-24,38 Q-34,12 -18,-10" fill="none" stroke="#FFFFFF" strokeWidth="5" strokeLinecap="round" className="dj-steam" />
              <path d="M0,36 Q12,8 -4,-20" fill="none" stroke="#FFFFFF" strokeWidth="5" strokeLinecap="round" className="dj-steam-delay" />
              <path d="M24,38 Q34,12 18,-10" fill="none" stroke="#FFFFFF" strokeWidth="5" strokeLinecap="round" className="dj-steam" />
            </g>

            {/* Packed delivery box ready on right side of counter */}
            <g transform="translate(940, 446)">
              <rect x="0" y="0" width="90" height="60" rx="8" fill="#C98A4B" stroke="#7A4F25" strokeWidth="3" />
              <rect x="0" y="20" width="90" height="12" fill="#D94826" />
              <path d="M24,0 Q45,-16 66,0" fill="none" stroke="#7A4F25" strokeWidth="4" />
            </g>
          </g>

          {/* ===== SCENE 2: DELIVERY AGENT PICKUP ===== */}
          <g style={{ opacity: s2, transition: "opacity 220ms linear" }}>
            {/* Restaurant facade */}
            <rect x="180" y="250" width="460" height="390" rx="18" fill="#D8B392" />
            {/* Striped awning */}
            <path d="M160,310 L660,310 L635,365 L185,365 Z" fill="#B84A27" />
            {[200, 290, 380, 470, 560].map((ax) => (
              <rect key={ax} x={ax} y="310" width="42" height="55" fill="#F6E6D4" opacity="0.7" />
            ))}
            {/* Serving window */}
            <rect x="270" y="420" width="280" height="150" rx="12" fill="#F7E4C8" stroke="#6F4E37" strokeWidth="5" />
            {/* Staff silhouette */}
            <circle cx="430" cy="472" r="24" fill="#E8B48A" />
            <rect x="402" y="498" width="56" height="70" rx="18" fill="#1F1B18" />

            {/* Moving parcel passed from staff to rider */}
            <g transform={`translate(${470 + parcelHandX}, 500)`}>
              <rect x="0" y="0" width="54" height="44" rx="6" fill="#C98A4B" stroke="#7A4F25" strokeWidth="2.5" />
              <rect x="0" y="16" width="54" height="8" fill="#D94826" />
            </g>

            {/* Parked delivery bike + rider */}
            <g transform="translate(820, 520)">
              {/* Wheels */}
              <circle cx="-62" cy="112" r="38" fill="#2A2420" stroke="#736559" strokeWidth="8" />
              <circle cx="72" cy="112" r="38" fill="#2A2420" stroke="#736559" strokeWidth="8" />
              {/* Frame */}
              <path d="M-62,112 L-18,62 L58,62 L72,112" fill="none" stroke="#B84A27" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round" />
              {/* Delivery bag on back */}
              <rect x="-112" y="14" width="66" height="58" rx="10" fill="#D94826" stroke="#7A2410" strokeWidth="3" />
              {/* Rider standing beside bike */}
              <g transform="translate(-14, -75)">
                <rect x="-24" y="54" width="48" height="82" rx="18" fill="#1F1B18" />
                <circle cx="0" cy="24" r="26" fill="#D94826" />
                <rect x="-2" y="12" width="28" height="16" rx="8" fill="#E6EEF5" />
              </g>
            </g>
          </g>

          {/* ===== SCENE 3: DELIVERY JOURNEY (CITY RIDE) ===== */}
          <g style={{ opacity: s3, transition: "opacity 220ms linear" }}>
            {/* Parallax city skyline */}
            <g transform={`translate(${skylineOffset}, 0)`}>
              {[80, 220, 390, 540, 720, 880, 1050, 1210, 1380, 1540].map((bx, i) => {
                const bh = 180 + (i % 4) * 55;
                return (
                  <g key={bx}>
                    <rect x={bx} y={640 - bh} width="120" height={bh} rx="8" fill={i % 2 === 0 ? "#8E7A69" : "#A6907C"} />
                    <rect x={bx + 20} y={640 - bh + 28} width="22" height="26" rx="3" fill="#F9E3B4" opacity="0.7" />
                    <rect x={bx + 70} y={640 - bh + 28} width="22" height="26" rx="3" fill="#F9E3B4" opacity="0.7" />
                    <rect x={bx + 20} y={640 - bh + 76} width="22" height="26" rx="3" fill="#F9E3B4" opacity="0.55" />
                  </g>
                );
              })}
              {/* Trees */}
              {[335, 675, 1005, 1335].map((tx) => (
                <g key={tx}>
                  <rect x={tx - 6} y="575" width="12" height="65" fill="#5D4037" />
                  <circle cx={tx} cy="555" r="36" fill="#4B7B49" />
                </g>
              ))}
            </g>

            {/* Scrolling dashed road line */}
            <line
              x1="-200"
              y1="745"
              x2="1640"
              y2="745"
              stroke="#EFE5D5"
              strokeWidth="8"
              strokeDasharray="64 56"
              strokeDashoffset={roadOffset}
              opacity="0.75"
            />

            {/* Riding motorcycle */}
            <g transform={`translate(${660 + bikeX}, 540)`} className="dj-bike-bob">
              {/* Headlight beam */}
              <polygon points="108,68 310,18 310,130" fill="#FFE7A8" opacity="0.28" />
              {/* Spinning spoked wheels */}
              <g transform="translate(-72, 108)" className="dj-wheel-spin">
                <circle r="40" fill="#2A2420" stroke="#7A6B5D" strokeWidth="8" />
                <line x1="-28" y1="0" x2="28" y2="0" stroke="#D5C8B8" strokeWidth="3" />
                <line x1="0" y1="-28" x2="0" y2="28" stroke="#D5C8B8" strokeWidth="3" />
              </g>
              <g transform="translate(82, 108)" className="dj-wheel-spin">
                <circle r="40" fill="#2A2420" stroke="#7A6B5D" strokeWidth="8" />
                <line x1="-28" y1="0" x2="28" y2="0" stroke="#D5C8B8" strokeWidth="3" />
                <line x1="0" y1="-28" x2="0" y2="28" stroke="#D5C8B8" strokeWidth="3" />
              </g>
              {/* Frame & delivery box */}
              <path d="M-72,108 L-16,52 L64,52 L82,108" fill="none" stroke="#D94826" strokeWidth="14" strokeLinecap="round" strokeLinejoin="round" />
              <rect x="-126" y="4" width="66" height="58" rx="10" fill="#D94826" stroke="#7A2410" strokeWidth="3" />
              {/* Rider leaning forward */}
              <g transform="rotate(14, -4, 42)">
                <rect x="-26" y="-8" width="46" height="68" rx="18" fill="#1F1B18" />
                <circle cx="0" cy="-34" r="25" fill="#D94826" />
                <rect x="2" y="-44" width="24" height="14" rx="7" fill="#E6EEF5" />
              </g>
              {/* Speed lines */}
              <line x1="-195" y1="24" x2="-145" y2="24" stroke="#B5A08B" strokeWidth="4" strokeLinecap="round" />
              <line x1="-215" y1="52" x2="-155" y2="52" stroke="#B5A08B" strokeWidth="4" strokeLinecap="round" />
            </g>
          </g>

          {/* ===== SCENE 4: CUSTOMER DELIVERY ===== */}
          <g style={{ opacity: s4, transition: "opacity 220ms linear" }}>
            {/* Cozy house */}
            <rect x="760" y="290" width="480" height="350" rx="14" fill="#E9D6BE" stroke="#A68B6D" strokeWidth="4" />
            <polygon points="720,300 1000,145 1280,300" fill="#9E4A2D" />
            {/* Warm porch light */}
            <circle cx="965" cy="360" r="26" fill="#FFD98E" opacity="0.7" />
            {/* Door opening smoothly with scroll */}
            <rect x="850" y="410" width="120" height="230" rx="6" fill="#3B2B22" />
            <rect
              x="850"
              y="410"
              width="120"
              height="230"
              rx="6"
              fill="#7A4F33"
              style={{
                transformOrigin: "850px 525px",
                transform: `perspective(400px) rotateY(-${doorAngle}deg)`,
              }}
            />

            {/* Smiling customer receiving food */}
            <g transform="translate(805, 455)">
              <rect x="-26" y="54" width="52" height="106" rx="20" fill="#3F7A6E" />
              <circle cx="0" cy="24" r="26" fill="#E8B48A" />
              <circle cx="-9" cy="20" r="3" fill="#2B211B" />
              <circle cx="9" cy="20" r="3" fill="#2B211B" />
              <path d="M-10,33 Q0,43 10,33" fill="none" stroke="#5A3726" strokeWidth="3" strokeLinecap="round" />
            </g>

            {/* Delivery agent handing parcel */}
            <g transform="translate(650, 455)">
              <rect x="-26" y="54" width="52" height="106" rx="20" fill="#1F1B18" />
              <circle cx="0" cy="24" r="26" fill="#D94826" />
              <rect x="2" y="12" width="24" height="14" rx="7" fill="#E6EEF5" />
              {/* Parcel handed over */}
              <rect x="52" y="64" width="60" height="48" rx="7" fill="#C98A4B" stroke="#7A4F25" strokeWidth="3" />
              <rect x="52" y="82" width="60" height="10" fill="#D94826" />
            </g>

            {/* Subtle celebration check mark */}
            <g transform="translate(745, 375)" className="dj-float">
              <circle r="28" fill="#15803D" />
              <path d="M-12,0 L-3,10 L14,-9" fill="none" stroke="#FFFFFF" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
            </g>
          </g>
        </svg>

        {/* Soft dimming veil so text & cards stay 100% crisp & readable */}
        <div
          className={`absolute inset-0 bg-gradient-to-b ${
            prominent
              ? "from-[#FAF7F2]/35 via-[#FAF7F2]/25 to-[#FAF7F2]/40"
              : "from-[#FAF7F2]/55 via-[#FAF7F2]/45 to-[#FAF7F2]/60"
          }`}
        />
      </div>
    </>
  );
}
