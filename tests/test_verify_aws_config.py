"""Evaluation of S3 and CloudFront settings, using hand-written API responses."""

import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import verify_aws_config as vc  # noqa: E402
from verify_aws_config import modern_tls  # noqa: E402

DIST = "EDFDVBD6EXAMPLE"


def good():
    return {
        "public_access_block": {
            "BlockPublicAcls": True, "IgnorePublicAcls": True,
            "BlockPublicPolicy": True, "RestrictPublicBuckets": True,
        },
        "policy_status": {"IsPublic": False},
        "bucket_policy": {"Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "cloudfront.amazonaws.com"},
                "Action": "s3:GetObject",
                "Condition": {"StringEquals": {"AWS:SourceArn": f"arn:aws:cloudfront::x:distribution/{DIST}"}},
            },
            {"Effect": "Deny", "Principal": "*", "Action": "s3:*"},
        ]},
        "distribution": {
            "Origins": {"Items": [{
                "DomainName": "my-bucket.s3.ap-south-2.amazonaws.com",
                "OriginAccessControlId": "OAC1",
                "S3OriginConfig": {"OriginAccessIdentity": ""},
            }]},
            "DefaultCacheBehavior": {
                "ViewerProtocolPolicy": "redirect-to-https",
                "ResponseHeadersPolicyId": "RHP1",
            },
        },
        "access_control": {
            "SigningBehavior": "always", "SigningProtocol": "sigv4",
            "OriginAccessControlOriginType": "s3",
        },
    }


def failures(data):
    return [name for name, ok in vc.evaluate(data, "my-bucket", DIST) if not ok]


class VerifyAwsConfigTests(unittest.TestCase):
    def test_correct_configuration_passes(self):
        self.assertEqual(failures(good()), [])

    def break_it(self, mutate):
        data = copy.deepcopy(good())
        mutate(data)
        return failures(data)

    def test_any_disabled_public_access_setting_fails(self):
        for key in good()["public_access_block"]:
            with self.subTest(setting=key):
                found = self.break_it(lambda d: d["public_access_block"].update({key: False}))
                self.assertEqual(found, ["block-public-access"])

    def test_public_bucket_policy_fails(self):
        found = self.break_it(lambda d: d["policy_status"].update(IsPublic=True))
        self.assertEqual(found, ["bucket-not-public"])

    def test_extra_reader_fails(self):
        extra = {"Effect": "Allow", "Principal": "*", "Action": "s3:GetObject"}
        found = self.break_it(lambda d: d["bucket_policy"]["Statement"].append(extra))
        self.assertEqual(found, ["only-this-distribution"])

    def test_policy_for_another_distribution_fails(self):
        def other(data):
            data["bucket_policy"]["Statement"][0]["Condition"]["StringEquals"]["AWS:SourceArn"] += "X"

        self.assertEqual(self.break_it(other), ["only-this-distribution"])

    def test_origin_without_access_control_fails(self):
        found = self.break_it(lambda d: d["distribution"]["Origins"]["Items"][0].update(OriginAccessControlId=""))
        self.assertEqual(found, ["origin-uses-oac"])

    def test_unsigned_access_control_fails(self):
        found = self.break_it(lambda d: d["access_control"].update(SigningBehavior="never"))
        self.assertEqual(found, ["oac-signs-sigv4"])

    def test_allowing_http_fails(self):
        found = self.break_it(lambda d: d["distribution"]["DefaultCacheBehavior"].update(ViewerProtocolPolicy="allow-all"))
        self.assertEqual(found, ["https-redirect"])

    def test_missing_headers_policy_fails(self):
        found = self.break_it(lambda d: d["distribution"]["DefaultCacheBehavior"].pop("ResponseHeadersPolicyId"))
        self.assertEqual(found, ["headers-policy-attached"])


class CustomDomainTests(unittest.TestCase):
    def test_a_custom_domain_must_require_tls_1_2(self):
        self.assertTrue(modern_tls({"Aliases": {"Quantity": 0}}))
        self.assertTrue(modern_tls({"Aliases": {"Quantity": 1},
                                    "ViewerCertificate": {"MinimumProtocolVersion": "TLSv1.2_2021"}}))
        self.assertFalse(modern_tls({"Aliases": {"Quantity": 1},
                                     "ViewerCertificate": {"MinimumProtocolVersion": "TLSv1"}}))


if __name__ == "__main__":
    unittest.main()
