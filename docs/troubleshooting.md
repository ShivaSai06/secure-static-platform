# Troubleshooting and failure scenarios

These are anticipated failures. The first deployment on 4 December 2026 succeeded without hitting them.

| Symptom | Likely cause | What to do |
|---|---|---|
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` | Subject does not match: wrong IDs, old format, or job not in the expected environment | Compare the stack parameters with `gh api repos/<o>/<r>/actions/oidc/customization/sub` |
| `Missing configuration: ...` | A variable or secret is not set | See the table in [bootstrap](bootstrap.md) |
| AWS jobs are skipped | `DEPLOY_ENABLED` is not `true`, or the run is not on `main` | Set the variable; run from `main` |
| `AccessDenied` during plan or apply | A provider call is not covered by the role | Add the single action to `bootstrap.yaml`, review, update the stack |
| CloudFront creation denied with a message about account verification | New accounts can be restricted | Open an AWS Support case; do not work around it |
| `Error acquiring the state lock` | A run was interrupted, or another is active | Confirm nothing is running, then `terraform force-unlock <id>` |
| Every page returns 403 | Bucket is empty (no `404.html` either) | Run the deploy workflow |
| Pages return 403 after deployment | Bucket policy or OAC mismatch | Run `verify_aws_config.py` |
| Old content still served | Invalidation failed or browser cache | Check the deploy log; hard refresh |
| Apply sits at `aws_acm_certificate_validation` | The DNS validation records are missing or proxied | Add them as DNS-only CNAMEs; apply waits up to 50 minutes |
| `direct-s3-denied` fails | The object is publicly readable | Treat as an incident: check Block Public Access and the bucket policy immediately |
| `security-headers` fails | Headers file and distribution differ | Apply Terraform, then invalidate |
| Destroy fails on the bucket | Objects or versions remain | Re-run destroy; it empties the bucket first |
| Accessibility or link check fails | Page regression or an external site is down | Read the job log before re-running |

## Met while adding the projects page

| What happened | Cause | Fix |
|---|---|---|
| Apply failed: not authorized to perform `cloudfront:TagResource` on a function | Provider default tags also apply to functions | add the three function tag actions to the bootstrap roles, then apply again |
| An apply stayed `pending` | A site deployment awaiting approval held the shared concurrency group | approve or cancel the waiting run |
| Cross-origin check returned 403 with `curl -I` | `-I` sends `HEAD`; the service allows `GET` only | test with a `GET` request |

## Failure behaviour

- **S3 unavailable:** cached objects are still served until they expire; uncached requests fail. There is no
  second origin.
- **Deploy fails midway:** assets upload before HTML and nothing is deleted until the end. Re-run it.
- **GitHub unavailable:** the site keeps serving; only changes stop.
