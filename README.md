# Secure Static Platform on AWS

[![Validate](https://github.com/ShivaSai06/secure-static-platform/actions/workflows/validate.yml/badge.svg)](https://github.com/ShivaSai06/secure-static-platform/actions/workflows/validate.yml)
[![Deploy website](https://github.com/ShivaSai06/secure-static-platform/actions/workflows/deploy-site.yml/badge.svg)](https://github.com/ShivaSai06/secure-static-platform/actions/workflows/deploy-site.yml)

A static website served by Amazon CloudFront from a **private** S3 bucket, provisioned with Terraform and
deployed by GitHub Actions using OpenID Connect (OIDC), with no stored AWS keys.

**Live site:** <https://static.ju25.uk> · **Projects page:** <https://projects.ju25.uk> ·
**Evidence:** [docs/evidence](docs/evidence/README.md) (deployed and verified on 4 December 2026)

## What the two hostnames show

| Address | Page | Contents |
|---|---|---|
| <https://static.ju25.uk> | Secure Edge Delivery Platform | a recorded request trace, the ten-step request lifecycle (purpose, configuration, boundary, failure mode), security controls with this page's own live response headers, the infrastructure with source links, the delivery timeline and verification results |
| <https://projects.ju25.uk> | Portfolio | experience, capabilities and both projects, with live build status, and case studies: [secure edge](https://projects.ju25.uk/projects/secure-edge.html), [container delivery](https://projects.ju25.uk/projects/container-delivery.html) |

Everything on them is labelled **live**, **recorded** (with its date) or an explanation. Professional experience
is stated separately from what these projects prove. The design and its sources are in
[portfolio design](docs/design-decisions/portfolio-design.md).

> The AWS account behind the live site is a time-limited Free plan. The link may stop working after
> January 2027; the code and evidence remain.

## Technologies

Terraform 1.16, AWS CloudFormation, Amazon S3, Amazon CloudFront (Origin Access Control, response headers),
AWS Certificate Manager, IAM with OIDC federation, GitHub Actions, Cloudflare DNS, Python (tests and
verification), Bash, HTML, CSS and JavaScript.

## Architecture

```mermaid
flowchart TB
    visitor(["Visitor"])
    cf["Amazon CloudFront<br/>HTTPS and security headers"]
    s3[("Private S3 bucket<br/>ap-south-2")]
    gha["GitHub Actions"]
    roles["IAM roles<br/>plan, apply, deploy"]

    visitor -->|"HTTPS"| cf
    cf -->|"Origin Access Control, SigV4"| s3
    visitor -.->|"direct request: 403"| s3
    gha -->|"OIDC token"| roles
    roles -->|"apply, invalidate"| cf
    roles -->|"upload files"| s3
```

**Request flow.** The hostname is a DNS-only CNAME at Cloudflare pointing to CloudFront. A visitor connects to CloudFront over HTTPS (HTTP is redirected). On a cache miss, CloudFront
signs a request to S3 with SigV4 through Origin Access Control. The bucket policy allows `s3:GetObject` only to
CloudFront acting for this one distribution. CloudFront adds security headers and caches the response.

**Deployment flow.** A pull request is validated and planned with a read-only role. After merge, infrastructure
changes wait for approval of the `infra` environment, and website changes wait for approval of `production`.
After publishing, the public behaviour and the AWS settings are checked.

## Engineering decisions

| Decision | Why | Alternative and trade-off |
|---|---|---|
| CloudFront with OAC, bucket private | Only one path to the content; HTTPS and headers in one place | S3 website hosting needs a public bucket and has no HTTPS |
| OAC, not Origin Access Identity | Current AWS mechanism; SigV4-signed | OAI is legacy |
| CloudFormation for bootstrap | No state file is needed to create the state bucket | Local Terraform has a chicken-and-egg problem |
| Three IAM roles | Each stage holds only what it needs | One role is simpler and far more powerful |
| S3 lock file for state | Supported since Terraform 1.10; no extra service | DynamoDB locking is deprecated |
| SSE-S3 | Content is public once served | A KMS key costs money and adds policy to maintain |
| No framework or build step | Nothing to compile or patch | A generator would help with many pages |
| PriceClass_200 | Includes edge locations in India | PriceClass_100 is narrower and excludes India |

## Repository layout

| Path | Contents |
|---|---|
| `site/` | Website: HTML, CSS, one small script, diagram |
| `infra/terraform/` | Platform infrastructure and mocked `terraform test` suite |
| `infra/bootstrap/` | CloudFormation: state bucket and three IAM roles |
| `scripts/` | Deploy, verify, empty-bucket and preview scripts |
| `tests/` | Python tests for site, scripts, workflows and IAM design |
| `.github/workflows/` | Validate, plan, apply, deploy, verify, destroy |
| `docs/` | Design, operations and interview notes |

## Deploy it

1. Create the repository and deploy the [bootstrap stack](docs/bootstrap.md) (state bucket and three roles).
2. Set the repository variables and secrets, then approve `terraform apply` ([deployment](docs/deployment.md)).
3. Optionally point your own domain at the distribution (same document).
4. Approve the website publish. The run finishes by testing the live site.

## Security, testing and cost

- **Security:** private origin, one permitted reader, strict response headers, TLS 1.2 on the custom domain,
  short-lived pipeline credentials split into three roles. Details and unavoidable wildcards:
  [security](docs/security.md).
- **CI/CD:** pull requests are validated and planned read-only; changes to AWS wait for an environment approval
  ([pipeline](docs/ci-cd.md)).
- **Testing:** unit tests for scripts, workflows, IAM design and the site; mocked `terraform test`; security
  scanners; then smoke and configuration checks against the live system.
- **Cost:** no always-on compute. Expected well under USD 0.10 a month at demonstration traffic
  ([cost](docs/cost.md)). Remove everything with [cleanup](docs/cleanup.md).

## Run the checks locally

Needs Terraform 1.16.x, Python 3.13 or later, Node 24 or later and `jq`. No AWS account and no Docker.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r tests/requirements.txt
python -m unittest discover -s tests
(cd infra/terraform && terraform init -backend=false && terraform test)
npm ci --ignore-scripts && npm run lint:html
python3 scripts/serve.py      # preview at http://127.0.0.1:8000 with the production headers
```

## Documentation

- [Architecture and components](docs/architecture.md) and [decision records](docs/adr/README.md)
- [Runbooks](docs/runbooks/README.md), each marked with when it was last exercised
- [Portfolio design decisions](docs/design-decisions/portfolio-design.md): references studied, direction, honesty rules
- [Security design and IAM](docs/security.md)
- [Bootstrap](docs/bootstrap.md) and [deployment](docs/deployment.md)
- [CI/CD pipeline](docs/ci-cd.md)
- [Troubleshooting and failure scenarios](docs/troubleshooting.md)
- [Rollback](docs/rollback.md)
- [Operating and extending](docs/extending.md)
- [Cost](docs/cost.md) and [cleanup](docs/cleanup.md)
- [Known limitations and future work](docs/limitations.md)
- [Interview questions](docs/interview-prep.md)

This is a portfolio project. It demonstrates specific practices and is not a complete enterprise platform.
