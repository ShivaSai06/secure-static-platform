# Publish an earlier version

**Last exercised:** 4 December 2026. Run
[47280411395](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47280411395) published the previous
commit and the live `version.json` showed `bd60884`; run
[47280738962](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47280738962) rolled forward and it
showed `d1bb75c`.

## 1. Find the commit

```bash
git log --oneline -- site
curl -s https://static.ju25.uk/version.json      # what is live now
```

## 2. Publish it

```bash
gh workflow run deploy-site.yml -f ref=<commit on main>
```

Approve `production`. `deploy_site.sh` uploads assets, then HTML, deletes files that no longer exist, invalidates
`/*` and waits. The verification job then checks HTTPS, the redirect, the headers, that S3 refuses direct access,
404 handling, and that `version.json` shows the commit you asked for.

## 3. Make it stick

Revert the bad change on `main`. Otherwise the next merge under `site/` publishes it again.

## If GitHub is unavailable

The bucket is versioned and keeps previous versions for 30 days. Restoring an object version by hand needs the
apply or an administrator role, and a CloudFront invalidation afterwards. This has not been done.
