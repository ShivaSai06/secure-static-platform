# Security design

## What is being protected

The ability to change what visitors see, the AWS account, and Terraform state. The website content is public.

## Origin protection

- All four S3 Block Public Access settings are on and object ACLs are disabled.
- The only `Allow` in the bucket policy is `s3:GetObject` for `cloudfront.amazonaws.com`, with `AWS:SourceArn`
  equal to this distribution. Without that condition, any distribution in any account could be pointed at the
  bucket and read it (the confused deputy problem).
- Requests without TLS are denied.

## Viewer protection

HTTP redirects to HTTPS. HSTS lasts a year. The Content Security Policy starts from `default-src 'none'` and
allows same-origin scripts, styles and images, so there is no inline code. It has two narrow exceptions for the
projects page: images from `github.com` (workflow badges) and requests to `https://app.ju25.uk` (build
information). The badge exception allows any image on `github.com`, because a content policy cannot limit images
to one path reliably across redirects. No third-party script can run.

## Pipeline identity

GitHub issues a short-lived OIDC token; AWS STS exchanges it for temporary credentials. Each trust policy pins
the audience `sts.amazonaws.com` and exact subjects with `StringEquals` (no wildcards).

Repositories created after 15 July 2026 use an immutable subject that includes numeric IDs, so a deleted and
re-registered name cannot reuse the trust:

```
repo:OWNER@OWNER_ID/REPO@REPO_ID:environment:NAME
```

| Role | Assumable by | Can |
|---|---|---|
| plan | pull requests of this repository; jobs on `main` without an environment | read state and platform configuration |
| apply | jobs in the `infra` environment | manage the site bucket, distribution, OAC, headers policy, certificate and functions; write state |
| deploy | jobs in the `production` environment | list, write and delete site objects; create invalidations |

No role has any IAM permission. The pipeline cannot grant itself more access.

The account's GitHub OIDC provider is shared with other work and is only referenced. If whatever owns it deletes
it, these pipelines stop authenticating.

## Permissions that could not be fully scoped

| Permission | Limit applied | What remains |
|---|---|---|
| `cloudfront:CreateDistribution` | requires the `Project` request tag | AWS gives no resource-level control |
| `cloudfront:TagResource` at creation | requires the `Project` request tag | the apply role could add this tag to another distribution and then manage it |
| Create origin access control / headers policy | none possible | resource `*` |
| Update or delete those two | restricted to their resource types | these cannot be tagged, so others in the account are reachable |
| Update or delete a distribution, invalidate | requires the `Project` resource tag | none |
| Cache policy lookup | read-only actions only | resource `*` |
| `acm:RequestCertificate` | requires the `Project` request tag | AWS gives no resource-level control |
| Certificate read, tag and delete | requires the `Project` resource tag, `us-east-1` | none |
| CloudFront Functions | function name prefix | any function with that prefix |
| Site bucket actions | bucket name prefix | any bucket with that prefix |

The apply role can change the bucket policy and Block Public Access of the site bucket. That is inherent in
managing the bucket, and is why it sits behind an approval.

The policies passed IAM Access Analyzer validation with no findings. That checks grammar and known problems. It
does **not** prove the permissions are sufficient; only a real apply will.

## Public repository precautions

- Role ARNs are GitHub **secrets**, and `mask-aws-account-id` is on, so the account ID is masked in logs.
- Terraform outputs contain no ARNs. State and plan files are never uploaded as artifacts.
- Forked pull requests get no OIDC token, and the plan job also skips them.
- Anyone with write access can edit a workflow on a branch and use the read-only plan role.
- Third-party actions are pinned to commit SHAs; downloaded scanners are checksum-verified.

## Required repository settings

These are not in code and must be set after the repository is created (see [bootstrap](bootstrap.md)):
required reviewers on `infra` and `production`, both limited to the `main` branch, and a protected `main` branch.

## Not included

WAF, access logging, GuardDuty and signed commits. See [limitations](limitations.md).
