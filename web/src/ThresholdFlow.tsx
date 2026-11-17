import type { CSSProperties } from 'react';

// Pure decoration: a repeating brand metaphor, never a processing indicator.
export function ThresholdFlow() {
  const particles = [
    [18, 28, 242, 39], [42, 51, 268, 39], [22, 73, 294, 39],
    [55, 94, 242, 65], [16, 113, 268, 65], [62, 35, 294, 65],
    [36, 103, 242, 91], [24, 62, 268, 91], [49, 119, 294, 91],
  ];
  return (
    <svg className="threshold-flow" viewBox="0 20 330 110" aria-hidden="true" focusable="false">
      <defs>
        <radialGradient id="threshold-ambient">
          <stop offset="0" stopColor="#8F80FA" stopOpacity=".16"/>
          <stop offset=".55" stopColor="#7BD0FF" stopOpacity=".06"/>
          <stop offset="1" stopColor="#051424" stopOpacity="0"/>
        </radialGradient>
        <linearGradient id="threshold-beam" gradientUnits="userSpaceOnUse" x1="160" y1="22" x2="160" y2="128">
          <stop offset="0" stopColor="#8F80FA" stopOpacity="0"/>
          <stop offset=".5" stopColor="#C7BFFF" stopOpacity="1"/>
          <stop offset="1" stopColor="#7BD0FF" stopOpacity="0"/>
        </linearGradient>
      </defs>
      <ellipse cx="160" cy="74" rx="150" ry="62" fill="url(#threshold-ambient)"/>
      <path className="flow-grid" d="M0 30H330M0 60H330M0 90H330M0 120H330M0 150H330M30 0V180M60 0V180M90 0V180M120 0V180M150 0V180M180 0V180M210 0V180M240 0V180M270 0V180M300 0V180"/>
      <path className="flow-connections" d="M18 28Q95 28 160 52T242 39M42 51Q105 51 160 52T268 39M22 73Q100 73 160 52T294 39M55 94Q110 94 160 74T242 65M16 113Q100 113 160 74T268 65M62 35Q110 35 160 74T294 65M36 103Q105 103 160 96T242 91M24 62Q100 62 160 96T268 91M49 119Q110 119 160 96T294 91"/>
      <rect className="threshold-halo" x="153" y="22" width="14" height="106" rx="7" fill="url(#threshold-beam)"/>
      <path className="threshold-boundary" d="M160 22V128" stroke="url(#threshold-beam)" strokeWidth="1.5"/>
      <g className="flow-output">{particles.map(([, , x, y], i) => <rect key={i} x={x - 4} y={y - 4} width="8" height="8" rx="2"/>)}</g>
      {particles.map(([x, y, endX, endY], i) => (
        <circle key={i} r="3" className="flow-particle" style={{
          '--start-x': `${x}px`, '--start-y': `${y}px`,
          '--gate-y': `${52 + Math.floor(i / 3) * 22}px`,
          '--end-x': `${endX}px`, '--end-y': `${endY}px`,
          animationDelay: `${-i * .47}s`,
        } as CSSProperties}/>
      ))}
    </svg>
  );
}
