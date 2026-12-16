// The settled SVG matches public/logo.svg; pause exists only during the intro.
export default function IntroLogo() {
  return (
    <svg data-intro-logo viewBox="0 0 96 96" aria-hidden="true"
      className="h-28 w-28 shrink-0 origin-top-left sm:h-36 sm:w-36">
      <rect x="2" y="2" width="92" height="92" rx="23" fill="#181b22" />
      <g data-intro-ring className="origin-center [transform-box:view-box]">
        <path d="M68 23a31 31 0 1 0 0 50" fill="none" stroke="#edbd75" strokeWidth="10" strokeLinecap="round" />
        <circle cx="19" cy="48" r="2" fill="#181b22" />
        <circle cx="28" cy="27" r="2" fill="#181b22" />
        <circle cx="28" cy="69" r="2" fill="#181b22" />
      </g>
      <g data-intro-pause>
        <rect x="38" y="33" width="9" height="30" rx="2" fill="#edbd75" />
        <rect x="53" y="33" width="9" height="30" rx="2" fill="#edbd75" />
      </g>
      <path data-intro-play d="M43 33v30l24-15z" fill="#edbd75" stroke="#edbd75" strokeWidth="3"
        strokeLinejoin="round" className="opacity-0" />
    </svg>
  )
}
