# 0004. CloudFormation bootstrap with three pipeline roles

Status: Accepted. Recorded 4 December 2026.

## Context

Terraform needs a state bucket before it can run, and the pipeline needs IAM roles before it can authenticate.
If the pipeline could create its own roles, it could grant itself anything.

## Decision

A CloudFormation template (`infra/bootstrap/bootstrap.yaml`), deployed once by a person after reading the change
set, creates:

- the state bucket (versioned, encrypted, TLS-only, `Retain` on delete);
- three roles: **plan** (read-only, pull requests and `main`), **apply** (`infra` environment) and **deploy**
  (`production` environment, site objects and invalidations only).

No role holds any IAM permission. Changing a role means editing the template and updating the stack by hand.

## Consequences

- No chicken-and-egg state problem, and the pipeline cannot escalate its own access.
- Two tools to know: CloudFormation for the foundation, Terraform for the platform.
- A missing permission is found at apply time and fixed in the template. This happened once: the apply role
  could not tag the routing function (run 47290690014), fixed by adding the three function tag actions.

## Rejected

- **Terraform for the bootstrap with local state.** The local state file would have to be kept somewhere.
- **One administrator role for the pipeline.** Simple, and every workflow could do anything.
