import Skeleton, { type SkeletonProps } from "@mui/material/Skeleton";

/**
 * DnaSkeleton – placeholder loading animation.
 *
 * Defaults to `variant="rounded"` to match the DNA border-radius tokens.
 */
export function DnaSkeleton(props: SkeletonProps) {
  return <Skeleton variant="rounded" animation="wave" {...props} />;
}
