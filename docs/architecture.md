# Architecture and components

The diagram is in the [README](../README.md) and on the website itself.

## Goal and non-goals

**Goal:** serve a small static site securely, deploy it automatically after approval, and be able to remove it.

**Not goals:** server-side code, user accounts, a database, multiple environments.

## Components

| Component | Defined in | Role |
|---|---|---|
| S3 site bucket | `infra/terraform/s3.tf` | Private origin; versioned, SSE-S3, ACLs disabled |
| Bucket policy | `infra/terraform/s3.tf` | Read for this distribution only; deny non-TLS |
| Origin Access Control | `infra/terraform/cloudfront.tf` | Makes CloudFront sign origin requests |
| Response headers policy | `infra/terraform/cloudfront.tf` | HSTS, CSP, nosniff, frame deny, referrer, permissions |
| CloudFront distribution | `infra/terraform/cloudfront.tf` | HTTPS endpoint, caching, error pages |
| Routing function (optional) | `infra/terraform/functions/showcase.js` | Opens the projects page for the showcase hostname |
| ACM certificate (optional) | `infra/terraform/domain.tf` | DNS-validated certificate in `us-east-1` for the custom hostnames |
| State bucket | `infra/bootstrap/bootstrap.yaml` | Terraform state and lock file |
| Plan, apply, deploy roles | `infra/bootstrap/bootstrap.yaml` | What GitHub Actions may do |

Header values live once, in `infra/terraform/security_headers.json`. Terraform, the local preview server and the
smoke tests all read that file.

## Request flow

1. DNS resolves the custom hostname (a CNAME at Cloudflare, DNS only) to a nearby CloudFront edge location.
2. An HTTP request receives a redirect to HTTPS.
3. The edge returns a cached object if it has one.
4. Otherwise CloudFront signs an S3 `GetObject` request (SigV4) and S3 evaluates the bucket policy.
5. CloudFront attaches the response headers, caches and returns the object.
6. A missing key produces S3 `403` (CloudFront has no list permission). CloudFront turns it into `404.html`
   with status 404.

## Projects page

One distribution serves both hostnames. A CloudFront Function runs on each viewer request: when the host is
`projects.ju25.uk` and the path is `/`, it forwards `/projects/index.html`. `/projects` does the same on any
host. Everything else passes through, so no second bucket, distribution or certificate is needed. The function is
created only when `SHOWCASE_DOMAIN` names one of `DOMAIN_NAMES`.

The page shows each project's current build by reading `/version.json` here and
`https://app.ju25.uk/api/info` from the [container platform](https://github.com/ShivaSai06/container-delivery-platform).
It works without JavaScript, shows "Not answering" when that service is stopped, and shows GitHub's own workflow
badges. Its metrics are dated readings typed into the page, not a live feed.

## Delivery flow

1. `deploy_site.sh` refuses to run if `index.html` or `404.html` is missing.
2. It adds `version.json` with the commit being published.
3. Assets upload first, then HTML, then files that no longer exist are deleted.
4. CloudFront is invalidated (`/*`) and the script waits for completion.
5. The verification workflow compares the live `version.json` with the published commit.

## Caching

HTML and `version.json` are sent with `no-cache`. Assets use five minutes because their names are not
fingerprinted. Every deployment also invalidates the cache.

## Approaches considered

| Approach | Trade-off | Chosen |
|---|---|---|
| Private S3 behind CloudFront with OAC | More resources to configure; private origin and HTTPS | Yes |
| S3 website endpoint | Very simple; public bucket and HTTP only | No |
| Managed hosting service such as Amplify Hosting | Least work; hides the parts this project exists to show | No |
