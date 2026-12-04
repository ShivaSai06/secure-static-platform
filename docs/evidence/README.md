# Evidence

Real results from 4 December 2026. Account identifiers are omitted. Workflow logs mask the account ID.
GitHub keeps run logs for a limited time, so the outputs that matter are copied here.

Base URL for run numbers: `https://github.com/ShivaSai06/secure-static-platform/actions/runs/<run>`

## Pipeline runs

| What | Run | Result |
|---|---|---|
| First validation on `main` | [47277615699](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47277615699) | success |
| Pull request: checks | [47278357846](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47278357846) | success |
| Pull request: plan with the read-only role | [47278357875](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47278357875) | 12 to add, 0 to change, 0 to destroy |
| Terraform apply (approved `infra`) | [47278600842](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47278600842) | 12 added, 0 changed, 0 destroyed |
| Website publish (approved `production`) | [47280027636](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47280027636) | success, all checks passed |
| Rollback to the previous commit | [47280411395](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47280411395) | live `version.json` showed `bd60884` |
| Roll forward again | [47280738962](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47280738962) | live `version.json` showed `d1bb75c` |
| Drift check | [47281053167](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47281053167) | `No changes` |

The `infra` and `production` approvals were given by the repository owner's account, which is also the author.
This is self-approval, not independent review.

## Projects page (added later the same day)

| What | Run | Result |
|---|---|---|
| Pull request plan | [47290483796](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47290483796) | 1 to add, 2 to change, 0 to destroy |
| First apply | [47290690014](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47290690014) | **failed**: the role could not tag the function |
| Publish and verify | [47290690185](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47290690185) | success |
| Apply after the permission fix | [47291433787](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47291433787) | 1 added, 1 changed, 0 destroyed |
| Drift check | [47293401149](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47293401149) | `No changes` |

Checked live afterwards: `https://projects.ju25.uk/` answered 200 with the projects page,
`https://static.ju25.uk/` still answered with the original home page, `/projects` on the static host answered with
the projects page, and a browser showed both projects' running commits and all four workflow badges. The content
policy now ends `connect-src 'self' https://app.ju25.uk; img-src 'self' https://github.com; ...`.

## Redesign (evening of the same day)

| What | Run | Result |
|---|---|---|
| Pull request #8 checks (after one link-check fix) | [47395959837](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47395959837) | success |
| Publish `35588be` (approved `production`) and verify | [47396256565](https://github.com/ShivaSai06/secure-static-platform/actions/runs/47396256565) | success: publish, AWS configuration checks, public behaviour checks |

No Terraform, IAM, DNS or content policy change was needed. Checked live at 18:21 UTC: `static.ju25.uk/`,
`projects.ju25.uk/`, both case studies and `static.ju25.uk/projects` answered 200 with the expected titles, an
unknown path answered 404 with the new 404 page, and `version.json` showed `35588be`. In a browser, the projects
page showed both projects as running, the home page displayed its own live response headers, there were no console
errors, and neither page scrolled sideways at 390 px.

| | Before | After |
|---|---|---|
| static.ju25.uk | ![Before](screenshots/before/static-desktop.png) | ![After](screenshots/static-desktop.png) |
| projects.ju25.uk | ![Before](screenshots/before/projects-desktop.png) | ![After](screenshots/projects-desktop.png) |
| projects.ju25.uk, 390 px | ![Before](screenshots/before/projects-mobile.png) | ![After](screenshots/projects-mobile.png) |
| static.ju25.uk, 390 px | ![Before](screenshots/before/static-mobile.png) | ![After](screenshots/static-mobile.png) |

The `before` folder also holds the container service before it had an interface (`app-desktop.png`,
`app-mobile.png`); its new interface is recorded in that repository's evidence.

The sections below record the first deployment.

## Live site checks

```
PASS  https-200           status 200
PASS  http-redirects      status 301, location https://static.ju25.uk/
PASS  security-headers    all present
PASS  direct-s3-denied    status 403
PASS  unknown-path-404    status 404
PASS  deployed-commit     expected d1bb75c8ede68b719f0e3667487c3fcfa91dd455, found the same
```

## AWS configuration checks

```
PASS  block-public-access
PASS  bucket-not-public
PASS  only-this-distribution
PASS  origin-uses-oac
PASS  oac-signs-sigv4
PASS  https-redirect
PASS  headers-policy-attached
PASS  modern-tls-on-custom-domain
```

The CloudFront distribution reported `Deployed`.

## Response headers

```
HTTP/2 200
server: CloudFront
content-type: text/html
x-frame-options: DENY
referrer-policy: strict-origin-when-cross-origin
content-security-policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests
x-content-type-options: nosniff
strict-transport-security: max-age=31536000; includeSubDomains
permissions-policy: camera=(), microphone=(), geolocation=(), payment=()
```

## Certificate and TLS

| Item | Result |
|---|---|
| Issuer | Amazon (ACM), DNS validated |
| Names | `static.ju25.uk`, `projects.ju25.uk` |
| Valid | 4 December 2026 to 20 June 2027 |
| TLS 1.1 request | refused with a protocol version alert |

## Content matches the source

SHA-256 of each file fetched from the live site equalled the file in Git at `d1bb75c`: `index.html`,
`404.html`, `styles.css`, `main.js`, `favicon.svg`, `robots.txt`, `assets/architecture.svg`,
`assets/architecture.mmd`.

## Local checks before publication

72 Python tests, 11 mocked Terraform tests, HTML validation, accessibility on two pages with no errors,
cfn-lint, Checkov with no failed checks, and a gitleaks scan with no findings. IAM Access Analyzer returned no
findings for the three role policies.

## Not tested

The destroy workflow has not been run, because the site is meant to stay up.
