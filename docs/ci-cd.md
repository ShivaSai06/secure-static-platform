# CI/CD pipeline

| Workflow | Trigger | AWS role | Approval |
|---|---|---|---|
| `validate.yml` | pull request, manual, called by apply and deploy | none | none |
| `terraform-plan.yml` | pull request touching Terraform, manual, called by apply | plan | none |
| `terraform-apply.yml` | push to `main` touching Terraform, manual | apply | `infra` |
| `deploy-site.yml` | push to `main` touching `site/`, manual | deploy | `production` |
| `verify-deployment.yml` | called by deploy, manual | plan | none |
| `terraform-destroy.yml` | manual only | apply | typed phrase and `infra` |

## What validation runs

| Job | Checks |
|---|---|
| Terraform | `fmt`, `validate`, mocked `test`, TFLint with the AWS ruleset |
| Security scans | cfn-lint, Checkov, gitleaks on full history, actionlint, ShellCheck |
| Website and repository tests | Python tests, html-validate, pa11y (WCAG 2 AA), external links |

Checkov skips are written next to the resource they apply to, each with a reason.

## Design choices

- **AWS jobs are opt-in.** Nothing contacts AWS until `DEPLOY_ENABLED` is `true`, so a fresh clone stays green.
- **Plan before approval.** The apply workflow prints a read-only plan, then waits. After approval it plans again
  and applies that plan file on the same runner. If something changed in between, the applied plan can differ
  from the one reviewed.
- **One concurrency group** (`platform-change`) stops apply, deploy and destroy from overlapping. GitHub keeps only
  one run waiting in a group, so a third queued change replaces the second.
- **No artifacts** carry plans or state, because public repository artifacts can be downloaded by others.
- **Untrusted input** reaches scripts only through environment variables.

The tests in `tests/test_workflows.py` fail if an action is not pinned, a role is used from the wrong
environment, account masking is off, or a workflow calls a script that does not exist.
