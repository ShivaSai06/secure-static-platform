# Deployment

Complete [bootstrap](bootstrap.md) first.

## First deployment

1. `gh variable set DEPLOY_ENABLED --body true`
2. `gh workflow run terraform-apply.yml`
3. Read the plan job's output. It should add resources only. Approve the `infra` environment.
4. Copy the three values from the apply run summary:

   ```bash
   gh variable set SITE_URL --body "https://<distribution>.cloudfront.net"
   gh variable set SITE_BUCKET --body "<bucket>"
   gh variable set DISTRIBUTION_ID --body "<id>"
   ```

5. `gh workflow run deploy-site.yml`, then approve `production`.
6. The run ends with the verification jobs. Save its link and output in [evidence](evidence/README.md).

Between steps 3 and 5 the bucket is empty, so the site answers with an error. That is expected.

## Routine changes

Open a pull request, wait for the checks, merge, approve the environment. Changes under `site/` publish the
site; changes under `infra/terraform/` apply infrastructure. If one merge changes both, approve `infra` first.

## Verify by hand

```bash
python3 scripts/verify_deployment.py --site-url "$SITE_URL" --bucket "$SITE_BUCKET"
```

The AWS configuration check needs read access to S3 and CloudFront:

```bash
python3 scripts/verify_aws_config.py --bucket "$SITE_BUCKET" --distribution-id "$DISTRIBUTION_ID"
```
