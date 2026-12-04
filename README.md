# Secure Static Platform on AWS

A static website served by Amazon CloudFront from a **private** S3 bucket, provisioned with Terraform and
deployed by GitHub Actions using OpenID Connect (OIDC), with no stored AWS keys.

> **Status:** implemented and checked offline. **Not yet deployed.** Results from a real deployment will be
> recorded in [docs/evidence](docs/evidence/README.md).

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

**Request flow.** A visitor connects to CloudFront over HTTPS (HTTP is redirected). On a cache miss, CloudFront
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

- [Architecture and components](docs/architecture.md)
- [Security design and IAM](docs/security.md)
- [Bootstrap](docs/bootstrap.md) and [deployment](docs/deployment.md)
- [CI/CD pipeline](docs/ci-cd.md)
- [Troubleshooting and failure scenarios](docs/troubleshooting.md)
- [Rollback](docs/rollback.md)
- [Cost](docs/cost.md) and [cleanup](docs/cleanup.md)
- [Known limitations and future work](docs/limitations.md)
- [Interview questions](docs/interview-prep.md)

This is a portfolio project. It demonstrates specific practices and is not a complete enterprise platform.
