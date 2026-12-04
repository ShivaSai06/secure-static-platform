#!/usr/bin/env python3
"""Inspect the deployed S3 bucket and CloudFront distribution with read-only
AWS CLI calls. Prints check names only, never ARNs or the account ID.

Usage: verify_aws_config.py --bucket <name> --distribution-id <id>
"""

import argparse
import json
import subprocess
import sys


def _aws(*args):
    output = subprocess.run(
        ["aws", *args, "--output", "json"], check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(output)


def gather(bucket, distribution_id):
    s3 = ["--bucket", bucket]
    distribution = _aws("cloudfront", "get-distribution-config", "--id", distribution_id)["DistributionConfig"]
    access_control_id = distribution["Origins"]["Items"][0].get("OriginAccessControlId")
    access_control = {}
    if access_control_id:
        access_control = _aws("cloudfront", "get-origin-access-control", "--id", access_control_id)[
            "OriginAccessControl"]["OriginAccessControlConfig"]
    return {
        "public_access_block": _aws("s3api", "get-public-access-block", *s3)["PublicAccessBlockConfiguration"],
        "policy_status": _aws("s3api", "get-bucket-policy-status", *s3)["PolicyStatus"],
        "bucket_policy": json.loads(_aws("s3api", "get-bucket-policy", *s3)["Policy"]),
        "distribution": distribution,
        "access_control": access_control,
    }


def modern_tls(distribution):
    """A custom domain must refuse old TLS. The default certificate cannot."""
    if not distribution.get("Aliases", {}).get("Quantity"):
        return True
    return distribution.get("ViewerCertificate", {}).get("MinimumProtocolVersion", "").startswith("TLSv1.2")


def evaluate(data, bucket, distribution_id):
    """Return a list of (check name, passed)."""
    block = data["public_access_block"]
    allows = [s for s in data["bucket_policy"]["Statement"] if s["Effect"] == "Allow"]
    origins = data["distribution"]["Origins"]["Items"]
    behaviour = data["distribution"]["DefaultCacheBehavior"]
    access_control = data["access_control"]

    def only_this_distribution(statement):
        source = statement.get("Condition", {}).get("StringEquals", {}).get("AWS:SourceArn", "")
        return (
            statement.get("Principal") == {"Service": "cloudfront.amazonaws.com"}
            and statement.get("Action") == "s3:GetObject"
            and source.endswith(f":distribution/{distribution_id}")
        )

    return [
        ("block-public-access", all(block.get(key) is True for key in (
            "BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets"))),
        ("bucket-not-public", data["policy_status"].get("IsPublic") is False),
        ("only-this-distribution", len(allows) == 1 and only_this_distribution(allows[0])),
        ("origin-uses-oac", len(origins) == 1
            and bool(origins[0].get("OriginAccessControlId"))
            and origins[0]["DomainName"].startswith(f"{bucket}.s3.")
            and not origins[0].get("S3OriginConfig", {}).get("OriginAccessIdentity")),
        ("oac-signs-sigv4", access_control.get("SigningBehavior") == "always"
            and access_control.get("SigningProtocol") == "sigv4"
            and access_control.get("OriginAccessControlOriginType") == "s3"),
        ("https-redirect", behaviour.get("ViewerProtocolPolicy") == "redirect-to-https"),
        ("headers-policy-attached", bool(behaviour.get("ResponseHeadersPolicyId"))),
        ("modern-tls-on-custom-domain", modern_tls(data["distribution"])),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--distribution-id", required=True)
    args = parser.parse_args()

    try:
        data = gather(args.bucket, args.distribution_id)
    except subprocess.CalledProcessError as error:
        # AWS error text can contain ARNs, so only the operation is shown.
        print(f"FAIL  could not read configuration ({' '.join(error.cmd[1:3])})")
        sys.exit(1)

    results = evaluate(data, args.bucket, args.distribution_id)
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
