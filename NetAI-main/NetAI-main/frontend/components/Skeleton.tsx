/** Loading placeholder matching Card styling — no layout jump when data lands. */
export default function Skeleton({ className = "" }: { className?: string }) {
  return (
    <div
      aria-hidden
      className={`animate-pulse rounded-lg border border-edge bg-panel ${className}`}
    />
  );
}

export function SkeletonRow() {
  return (
    <div className="flex flex-wrap items-center gap-3 px-4 py-3">
      <span className="h-2.5 w-2.5 rounded-full bg-edge" />
      <span className="h-3 w-24 rounded bg-edge" />
      <span className="h-3 w-40 rounded bg-edge sm:w-64" />
      <span className="ml-auto h-3 w-16 rounded bg-edge" />
    </div>
  );
}