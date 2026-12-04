# Architecture decision records

Each record states one decision, its context, what it costs and what was rejected. They were written on
4 December 2026, after the platform was built and deployed that day, so they record decisions already taken in
the Terraform, the bootstrap template and the workflows. The design of the pages themselves is recorded separately
in [portfolio design](../design-decisions/portfolio-design.md).

| # | Decision | Status |
|---|---|---|
| [0001](0001-private-s3-behind-cloudfront.md) | Private S3 bucket behind CloudFront | Accepted |
| [0002](0002-origin-access-control.md) | Origin Access Control, not Origin Access Identity | Accepted |
| [0003](0003-github-oidc.md) | GitHub OIDC, no stored access keys | Accepted |
| [0004](0004-cloudformation-bootstrap.md) | CloudFormation bootstrap with three pipeline roles | Accepted |
| [0005](0005-s3-native-state-locking.md) | S3 lock files for Terraform state, no DynamoDB | Accepted |
| [0006](0006-no-build-step.md) | No framework or build step for the site | Accepted |
| [0007](0007-one-distribution-two-hostnames.md) | One distribution for two hostnames, routed by a CloudFront Function | Accepted |

To change a decision, add a record that supersedes it.
