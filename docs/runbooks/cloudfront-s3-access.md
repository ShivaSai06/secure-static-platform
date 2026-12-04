# CloudFront cannot read S3

**Last exercised:** not as an incident. `scripts/verify_aws_config.py` checks the same conditions against the
live configuration after every publish (`block-public-access`, `bucket-not-public`, `only-this-distribution`,
`origin-uses-oac`, `oac-signs-sigv4`); all passed on 4 December 2026 ([evidence](../evidence/README.md)).

## Symptoms

- Pages that are not cached return the site's 404 page (CloudFront maps S3 `403` to `404.html`).
- `verify_deployment.py` fails `https-200` while `unknown-path-404` still passes.
- `verify_aws_config.py` fails one of the checks above.

## Why the symptom is a 404

CloudFront has `s3:GetObject` but not `s3:ListBucket`, so S3 answers **403** for both "denied" and "no such key".
The distribution turns 403 into the 404 page. A broken origin therefore looks like every page is missing.

## 1. Is it the content or the access?

```bash
gh run list --workflow deploy-site.yml --limit 3      # did a publish just delete files?
gh workflow run verify-deployment.yml                 # runs both verification scripts with the plan role
```

An empty bucket also produces this. If the last publish failed midway, re-run it: assets go first, and nothing is
deleted until the end.

## 2. If a configuration check failed

| Failed check | Meaning | Fix |
|---|---|---|
| `only-this-distribution` | The bucket policy no longer names this distribution's ARN, or allows something else | Run Terraform apply; never edit the policy in the console |
| `origin-uses-oac` / `oac-signs-sigv4` | The origin lost its OAC or signing changed | Run Terraform apply |
| `block-public-access` / `bucket-not-public` | Somebody made the bucket public | **Treat as an incident**: re-apply at once, then find who changed it (CloudTrail) |

Terraform is the source of truth. A plan from a pull request (read-only role) shows the drift before you apply:

```bash
gh workflow run terraform-plan.yml
```

## 3. Confirm

```bash
curl -sI https://static.ju25.uk/ | head -1          # 200
curl -s https://static.ju25.uk/version.json         # the expected commit
```
