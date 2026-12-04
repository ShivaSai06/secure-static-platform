# Operating and extending

## Day to day

| Task | How |
|---|---|
| Change the website | edit `site/`, preview with `python3 scripts/serve.py`, open a pull request, approve `production` |
| Change infrastructure | edit `infra/terraform/`, read the plan on the pull request, approve `infra` |
| Check the live system | `gh workflow run verify-deployment.yml` |
| Check for drift | `gh workflow run terraform-plan.yml`; expect `No changes` |
| Go back | [rollback](rollback.md) |
| Something failed | [troubleshooting](troubleshooting.md) |

Weekly: look at Dependabot pull requests and the billing page. The certificate renews by itself while its
validation records stay in DNS.

## Extending

**Add a page.** Put the HTML under `site/`. The tests require a language, title, one heading, a `main` element
and a description, and forbid inline code. Add the address to `.pa11yci.json`.

**Load something from another origin.** Add the narrowest possible source to the content policy in
`infra/terraform/security_headers.json`, with a test that names it.

**Add an AWS resource.** Write the `terraform test` assertion first, then the resource, then the exact actions in
`infra/bootstrap/bootstrap.yaml` with a test. Remember that default tags need the service's tagging actions.
Update the stack through a change set and read it before executing.

**Add access logs or an uptime check.** CloudFront standard logging to a second private bucket, or a Route 53
health check with a CloudWatch alarm. Both cost money; update [cost](cost.md).
