# Runbooks

Procedures for operating the platform. Each says when it was last **actually exercised**, or that it has not
been. Region for the state and roles: `ap-south-2`; the certificate is in `us-east-1`, as CloudFront requires.

| Runbook | Use when | Last exercised |
|---|---|---|
| [Publish an earlier version](site-rollback.md) | A published page is wrong | 4 Dec 2026: rollback run 47280411395, roll forward run 47280738962 |
| [CloudFront cannot read S3](cloudfront-s3-access.md) | Every uncached page returns the 404 page, or `verify_aws_config.py` fails | Not as an incident; the checks run on every publish |
| [Pipeline cannot assume a role](oidc-failures.md) | `Not authorized to perform sts:AssumeRoleWithWebIdentity` | Not as an incident; trust conditions are tested on every pull request |
| [Certificate or DNS problem](certificate-and-dns.md) | TLS error, name not resolving, apply waiting at validation | Partly: certificate validation on the first apply, 4 Dec 2026 |
| [Terraform state and locks](terraform-state.md) | `Error acquiring the state lock`, or damaged state | **Not exercised** |

The anticipated failures and their symptoms are also listed in [troubleshooting](../troubleshooting.md).
