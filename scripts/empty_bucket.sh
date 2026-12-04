#!/usr/bin/env bash
# Delete every object version in this project's site bucket, so that Terraform
# can delete the bucket. Irreversible. Used only by the destroy workflow.
# Usage: empty_bucket.sh <bucket>
set -euo pipefail

bucket="${1:-}"
prefix="${PROJECT_NAME:-secure-static-platform}-site-"

case "$bucket" in
  "$prefix"?*) ;;
  *) echo "Refusing: '$bucket' is not a $prefix* bucket" >&2; exit 1 ;;
esac

batch="$(mktemp)"
trap 'rm -f "$batch"' EXIT
removed=0

while true; do
  aws s3api list-object-versions --bucket "$bucket" --max-keys 500 --no-paginate --output json |
    jq '{Objects: [(.Versions // [])[], (.DeleteMarkers // [])[] | {Key, VersionId}], Quiet: true}' > "$batch"
  count="$(jq '.Objects | length' "$batch")"
  [ "$count" -gt 0 ] || break

  result="$(aws s3api delete-objects --bucket "$bucket" --delete "file://$batch" --output json)"
  if [ -n "$result" ] && [ "$(jq '(.Errors // []) | length' <<< "$result")" -gt 0 ]; then
    echo "Some objects could not be deleted:" >&2
    jq -r '.Errors[] | "\(.Key): \(.Code)"' <<< "$result" >&2
    exit 1
  fi
  removed=$((removed + count))
done

echo "Removed $removed object versions and delete markers from $bucket"
