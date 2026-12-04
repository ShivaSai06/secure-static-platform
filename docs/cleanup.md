# Cleanup

**Deletion is irreversible.** Save any evidence you want first.

## 1. Destroy the platform

```bash
gh workflow run terraform-destroy.yml -f confirm="destroy secure-static-platform"
```

Approve `infra`. The workflow empties the versioned site bucket, then runs `terraform destroy`. Deleting a
CloudFront distribution means disabling it first, so this can take several minutes.

Then stop further runs:

```bash
gh variable set DEPLOY_ENABLED --body false
```

## DNS records

With a custom domain, delete only the records added for this project: the `static` and `projects` CNAMEs and
the two `_...` ACM validation CNAMEs. Delete the hostname CNAMEs **before** the distribution, so that no record
is left pointing at a CloudFront name you no longer control. Touch nothing else in the zone.

## 2. Remove the bootstrap (optional)

Only after the platform is destroyed, because the roles and state are needed to destroy it.

```bash
aws cloudformation delete-stack --region ap-south-2 --stack-name secure-static-platform-bootstrap
```

The state bucket is retained on purpose. To remove it, open it in the S3 console, check the name starts with
`secure-static-platform-tfstate-`, choose **Empty**, then **Delete**. `scripts/empty_bucket.sh` refuses state
buckets by design.

The shared GitHub OIDC provider is not part of this stack. **Leave it in place.**

## 3. Check nothing is left

- CloudFront console: no distribution, origin access control or headers policy named `secure-static-platform`.
- S3 console: no bucket starting with `secure-static-platform-`.
- IAM console: no role starting with `secure-static-platform-gha-`.
- Billing: check again after a few days.
