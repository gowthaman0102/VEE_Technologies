export function Skeleton({ className = "" }: { className?: string }) {
  return (
    <div
      className={`nova-skeleton rounded-md bg-surface-sunken motion-reduce:animate-none ${className}`}
      aria-hidden="true"
    />
  );
}
