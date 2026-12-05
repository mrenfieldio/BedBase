export default function BedBaseLogo({ size = 28 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 96 96"
      role="img"
      aria-label="BedBase"
    >
      <path
        fill="currentColor"
        fillRule="evenodd"
        d="M14 10H48A18 18 0 0 1 48 46H54A20 20 0 0 1 54 86H14ZM28 22H46A6 6 0 0 1 46 34H28ZM28 58H52A8 8 0 0 1 52 74H28Z"
      />
      <circle cx="37" cy="28" r="3.5" fill="#F5A524" />
      <circle cx="37" cy="66" r="4.5" fill="#F5A524" />
    </svg>
  );
}