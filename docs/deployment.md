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

## Custom domain

The domain's DNS is hosted at Cloudflare; AWS holds only the certificate and the distribution.

1. `gh variable set DOMAIN_NAMES --body '["static.example.com","projects.example.com"]'`
2. Run the apply workflow. It requests an ACM certificate in `us-east-1` and waits for it to be issued.
3. While it waits, read the validation records and add each as a **DNS only** CNAME:

   ```bash
   aws acm list-certificates --region us-east-1
   aws acm describe-certificate --region us-east-1 --certificate-arn <arn> \
     --query 'Certificate.DomainValidationOptions[].ResourceRecord'
   ```

4. When apply finishes, add a **DNS only** CNAME for each hostname pointing at the CloudFront domain shown in
   the run summary.
5. `gh variable set SITE_URL --body "https://static.example.com"`, then run the verification workflow.

Only add records; leave the zone's existing records alone. Keep the validation records, because ACM uses them to
renew the certificate. Records are DNS only so that CloudFront, not Cloudflare, terminates TLS.

**Projects page:** `gh variable set SHOWCASE_DOMAIN --body projects.example.com`, then apply. The page's text,
links and the allowed origin in `security_headers.json` are specific to this deployment; change them for yours.

**Rollback:** delete the two hostname CNAMEs, delete the `SHOWCASE_DOMAIN` variable, set `DOMAIN_NAMES` to `[]`
and apply. The site stays reachable on its
`cloudfront.net` address, and the certificate is deleted.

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
