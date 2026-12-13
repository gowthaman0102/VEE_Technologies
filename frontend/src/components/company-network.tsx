import { useId } from "react";

// Paths and building edges follow the illustration in 1086 x 362 design units.
// These are decorative symbols, independent of the interactive presence map.
const routes = [
  "M504 116 Q568 82 648 123 L678 146",
  "M530 240 Q580 158 677 161",
  "M648 123 Q665 110 686 111",
  "M746 110 Q829 37 941 86 L972 111",
  "M827 169 L861 190 Q903 126 972 111",
  "M861 190 Q903 212 917 254",
];
const nodes = [[568,79], [584,186], [648,123], [799,80], [861,190], [972,111]];

function Profile({ glass, accent }: { glass: string; accent: string }) {
  return (
    <g className="company-profile">
      <rect width="112" height="82" rx="9" fill={glass} stroke="#977cfa" strokeWidth=".9" />
      <rect x="10" y="11" width="35" height="35" rx="6" fill="#654ed5" opacity=".46" />
      <path d="M17 39V26l9-3v16m0-16v-5l11 3v18M15 39h25M21 29v1m0 4v1m10-11v1m0 4v1m0 4v1"
        stroke="#d9ceff" strokeWidth="1.6" strokeLinecap="round" fill="none" />
      <path d="M55 18h40M55 28h29M55 38h19" stroke="#9276fd" strokeWidth="4" strokeLinecap="round" />
      <path d="M11 68l16-7 12 3 21-10 17 6 22-11" stroke={accent} strokeWidth="1.7" fill="none" />
      <circle cx="99" cy="49" r="2.7" fill={accent} />
    </g>
  );
}

export function CompanyNetwork() {
  const id = useId();
  const glass = `url(#${id}-glass)`;
  const glow = `url(#${id}-glow)`;
  return (
    <>
      <defs>
        <linearGradient id={`${id}-glass`} x2="1" y2="1">
          <stop stopColor="#49358c" stopOpacity=".95" />
          <stop offset=".46" stopColor="#211852" stopOpacity=".94" />
          <stop offset="1" stopColor="#362478" stopOpacity=".9" />
        </linearGradient>
        <radialGradient id={`${id}-glow`}>
          <stop stopColor="#f1eaff" />
          <stop offset=".3" stopColor="#ac84ff" stopOpacity=".8" />
          <stop offset="1" stopColor="#8960f5" stopOpacity="0" />
        </radialGradient>
        <clipPath id={`${id}-pane`}>
          <path d="M689 107L818 117Q830 118 830 130V225Q830 238 817 238L689 235Q676 235 676 222V119Q676 106 689 107" />
        </clipPath>
      </defs>
      {routes.map((d, i) => (
        <g key={d} fill="none" strokeLinecap="round">
          <path d={d} stroke="#8960f5" opacity=".5" />
          <path className="signal-trace" d={d} stroke="#c2acff" pathLength="100"
            strokeDasharray="12 88" style={{ animationDelay: -i * 1.3 + "s" }} />
          <path className="signal-trace company-spark" d={d} stroke="#ede3ff" pathLength="100"
            strokeDasharray=".2 99.8" strokeDashoffset="-12" style={{ animationDelay: -i * 1.3 + "s" }} />
        </g>
      ))}
      {nodes.map(([cx,cy], i) => (
        <circle key={cx} className="company-pulse" cx={cx} cy={cy} r="17" fill={glow}
          style={{ animationDelay: -i * .61 + "s" }} />
      ))}
      <g clipPath={`url(#${id}-pane)`}>
        <path className="company-edge" d="M700 211V169L718 162L727 167V138L756 126L779 138V167L790 162L806 170V215M756 126V212M695 216H813"
          stroke="#e4d6ff" strokeWidth="1.8" fill="none" />
        <path className="company-sheen" d="M580 245L655 90H690L615 245Z" fill="#e2d9ff" />
      </g>
      <g transform="translate(435 194) skewY(2)">
        <Profile glass={glass} accent="#939dff" />
      </g>
      <g transform="translate(907 208) skewY(4)">
        <Profile glass={glass} accent="#c2acff" />
      </g>
    </>
  );
}
