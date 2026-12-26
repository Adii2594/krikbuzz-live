export function MatchCardSkeleton() {
  return (
    <div className="card-surface p-5 animate-pulse space-y-4">
      <div className="flex justify-between">
        <div className="h-4 w-28 bg-navy-800 rounded" />
        <div className="h-5 w-16 bg-navy-800 rounded-full" />
      </div>
      <div className="space-y-3">
        <div className="flex justify-between items-center">
          <div className="h-6 w-32 bg-navy-800 rounded" />
          <div className="h-6 w-16 bg-navy-800 rounded" />
        </div>
        <div className="flex justify-between items-center">
          <div className="h-6 w-32 bg-navy-800 rounded" />
          <div className="h-6 w-16 bg-navy-800 rounded" />
        </div>
      </div>
      <div className="h-4 w-48 bg-navy-800 rounded" />
    </div>
  );
}

export function MatchCentreSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="card-surface p-6 h-48" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card-surface h-96" />
        <div className="card-surface h-96" />
      </div>
    </div>
  );
}
