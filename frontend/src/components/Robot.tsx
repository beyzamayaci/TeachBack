import type { CSSProperties } from "react";

const INK = "#1A1030";
const SHELL = "#F4F2FF";
const MINT = "#8FF0D0";

/** The TeachBack robot standing up: the mascot's own head on a body drawn in the same style. One arm waves. */
export function StandingRobot({ width = 200, style }: { width?: number; style?: CSSProperties }) {
  const limb = (d: string) => (
    <>
      <path d={d} stroke={INK} strokeWidth={19} strokeLinecap="round" fill="none" />
      <path d={d} stroke={SHELL} strokeWidth={12} strokeLinecap="round" fill="none" />
    </>
  );
  return (
    <svg className="robot-standing" viewBox="0 0 220 330" width={width} height={(width * 330) / 220} role="img" aria-label="TeachBack robot" style={style}>
      <ellipse cx="110" cy="316" rx="56" ry="8" fill={INK} opacity="0.18" />
      {/* legs and feet */}
      <rect x="88" y="222" width="17" height="64" rx="8" fill={SHELL} stroke={INK} strokeWidth="3" />
      <rect x="115" y="222" width="17" height="64" rx="8" fill={SHELL} stroke={INK} strokeWidth="3" />
      <path d="M78 306 q0 -20 16 -20 h6 q10 0 10 10 v10 z" fill={INK} />
      <path d="M142 306 q0 -20 -16 -20 h-6 q-10 0 -10 10 v10 z" fill={INK} />
      <rect x="76" y="298" width="36" height="8" rx="4" fill={MINT} stroke={INK} strokeWidth="3" />
      <rect x="108" y="298" width="36" height="8" rx="4" fill={MINT} stroke={INK} strokeWidth="3" />
      {/* arm that hangs */}
      {limb("M72 168 Q52 190 54 222")}
      <circle cx="54" cy="226" r="9" fill={MINT} stroke={INK} strokeWidth="3" />
      {/* torso */}
      <rect x="68" y="132" width="84" height="98" rx="32" fill={SHELL} stroke={INK} strokeWidth="3.5" />
      <rect x="88" y="160" width="44" height="34" rx="11" fill={INK} />
      <path d="M98 178 q12 10 24 0" stroke={MINT} strokeWidth="4" strokeLinecap="round" fill="none" />
      <circle cx="100" cy="171" r="3.2" fill={MINT} /><circle cx="120" cy="171" r="3.2" fill={MINT} />
      <rect x="92" y="206" width="36" height="7" rx="3.5" fill={MINT} opacity="0.7" />
      {/* arm that waves */}
      <g className="robot-wave">
        {limb("M148 168 Q176 160 186 124")}
        <circle cx="187" cy="118" r="9" fill={MINT} stroke={INK} strokeWidth="3" />
      </g>
      {/* the mascot head from the logo */}
      <image href="/mascot.png" x="30" y="0" width="160" height="160" />
    </svg>
  );
}

/** Just the head, for chat messages. `talking` makes it bob while it "speaks". */
export function RobotAvatar({ size = 64, talking = false }: { size?: number; talking?: boolean }) {
  return <img className={`robot-avatar${talking ? " talking" : ""}`} src="/mascot.png" width={size} height={size} alt="" aria-hidden="true" />;
}
