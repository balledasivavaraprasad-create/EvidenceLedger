export interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className = "h-5 w-full" }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      data-skeleton
      className={`animate-pulse rounded-md bg-[#131313]/8 ${className}`}
    />
  );
}

export function CardSkeleton() {
  return (
    <div
      aria-hidden="true"
      data-skeleton
      className="space-y-3 rounded-xl border border-[#131313]/10 bg-white/80 p-5"
    >
      <Skeleton className="h-4 w-28" />
      <Skeleton className="h-6 w-3/4" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-2/3" />
    </div>
  );
}
