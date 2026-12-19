/** A form with one line ticked. */
export default function Logo({ size = 40 }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <rect width="48" height="48" rx="13" fill="#ffb81c" />
      <path d="M14 9h15l7 7v23H14z" fill="#fff" />
      <path d="M29 9v7h7z" fill="#cfe3e0" />
      <path d="M18.500 21h11M18.500 26h7" stroke="#8fb5b0" strokeWidth="2.500" strokeLinecap="round" />
      <path d="m19 32.500 4 4L33 25.500" fill="none" stroke="#0b5d57" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
