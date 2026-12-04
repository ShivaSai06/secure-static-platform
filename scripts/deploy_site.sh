#!/usr/bin/env bash
# Publish a website directory to the private bucket and clear the CDN cache.
# Usage: SITE_BUCKET=... DISTRIBUTION_ID=... COMMIT_SHA=... deploy_site.sh <site dir>
set -euo pipefail

site="${1:?usage: deploy_site.sh <site dir>}"
: "${SITE_BUCKET:?SITE_BUCKET is required}"
: "${DISTRIBUTION_ID:?DISTRIBUTION_ID is required}"
: "${COMMIT_SHA:?COMMIT_SHA is required}"

# A symlink could point anywhere on the runner and publish what it finds there.
while [[ "$site" == */?* && "$site" == */ ]]; do site="${site%/}"; done
if [ -L "$site" ] || [ -n "$(find "$site" -type l -print)" ]; then
  echo "Refusing to publish: $site is or contains a symbolic link" >&2
  exit 1
fi

# A sync with --delete from a wrong or half-empty folder would wipe the site.
for page in index.html 404.html; do
  [ -s "$site/$page" ] || { echo "Refusing to publish: $site/$page is missing or empty" >&2; exit 1; }
done

staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT
cp -RP "$site/." "$staging/"
printf '{"commit": "%s"}\n' "$COMMIT_SHA" > "$staging/version.json"

# Assets first, so that new pages never point at files that are not there yet.
aws s3 sync "$staging" "s3://$SITE_BUCKET" --no-progress --no-follow-symlinks \
  --exclude "*.html" --exclude "*.mmd" --exclude "version.json" \
  --cache-control "public, max-age=300"
aws s3 cp "$staging" "s3://$SITE_BUCKET" --recursive --no-progress --no-follow-symlinks \
  --exclude "*" --include "*.mmd" \
  --content-type "text/plain; charset=utf-8" --cache-control "public, max-age=300"
aws s3 cp "$staging" "s3://$SITE_BUCKET" --recursive --no-progress --no-follow-symlinks \
  --exclude "*" --include "*.html" --include "version.json" \
  --cache-control "no-cache"
# Everything current is uploaded; this pass only removes files that are gone.
aws s3 sync "$staging" "s3://$SITE_BUCKET" --no-progress --no-follow-symlinks --delete --size-only

invalidation="$(aws cloudfront create-invalidation \
  --distribution-id "$DISTRIBUTION_ID" --paths "/*" \
  --query "Invalidation.Id" --output text)"
aws cloudfront wait invalidation-completed \
  --distribution-id "$DISTRIBUTION_ID" --id "$invalidation"

echo "Published commit $COMMIT_SHA"
