"""Security properties of the bootstrap CloudFormation template."""

import re
import unittest

from cfn import actions, as_list, load_template, statements

ROLES = ("PlanRole", "ApplyRole", "DeployRole")
SUBJECT = "repo:${GitHubOwner}@${GitHubOwnerId}/${GitHubRepo}@${GitHubRepoId}:"

# Actions that AWS cannot restrict to a resource ARN, or read-only lookups.
MAY_USE_ANY_RESOURCE = {
    "cloudfront:CreateDistribution",
    "cloudfront:CreateOriginAccessControl",
    "cloudfront:CreateResponseHeadersPolicy",
    "cloudfront:ListCachePolicies",
    "cloudfront:GetCachePolicy",
    "cloudfront:GetCachePolicyConfig",
    "acm:RequestCertificate",
}


class BootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = load_template()
        cls.resources = cls.template["Resources"]

    def trust(self, role):
        document = self.resources[role]["Properties"]["AssumeRolePolicyDocument"]
        self.assertEqual(len(document["Statement"]), 1)
        return document["Statement"][0]

    def subjects(self, role):
        condition = self.trust(role)["Condition"]
        self.assertEqual(list(condition), ["StringEquals"], "no wildcard matching")
        values = as_list(condition["StringEquals"]["token.actions.githubusercontent.com:sub"])
        return {v["Fn::Sub"] for v in values}

    def test_shared_oidc_provider_is_referenced_not_created(self):
        types = {r["Type"] for r in self.resources.values()}
        self.assertNotIn("AWS::IAM::OIDCProvider", types)
        for role in ROLES:
            principal = self.trust(role)["Principal"]["Federated"]["Fn::Sub"]
            self.assertTrue(principal.endswith(":oidc-provider/token.actions.githubusercontent.com"))

    def test_exactly_three_roles(self):
        roles = [n for n, r in self.resources.items() if r["Type"] == "AWS::IAM::Role"]
        self.assertEqual(sorted(roles), sorted(ROLES))

    def test_every_role_pins_the_audience(self):
        for role in ROLES:
            with self.subTest(role=role):
                equals = self.trust(role)["Condition"]["StringEquals"]
                self.assertEqual(equals["token.actions.githubusercontent.com:aud"], "sts.amazonaws.com")
                self.assertEqual(self.trust(role)["Action"], "sts:AssumeRoleWithWebIdentity")

    def test_each_role_trusts_only_its_own_subjects(self):
        self.assertEqual(self.subjects("PlanRole"), {
            SUBJECT + "pull_request",
            SUBJECT + "ref:refs/heads/${MainBranch}",
        })
        self.assertEqual(self.subjects("ApplyRole"), {SUBJECT + "environment:${InfraEnvironmentName}"})
        self.assertEqual(self.subjects("DeployRole"), {SUBJECT + "environment:${ProductionEnvironmentName}"})

    def test_repository_identity_comes_from_parameters_without_defaults(self):
        parameters = self.template["Parameters"]
        for name in ("GitHubOwner", "GitHubOwnerId", "GitHubRepo", "GitHubRepoId"):
            with self.subTest(parameter=name):
                self.assertNotIn("Default", parameters[name])

    def test_no_role_can_touch_iam_or_use_broad_wildcards(self):
        for role in ROLES:
            for action in actions(self.resources[role]):
                with self.subTest(role=role, action=action):
                    self.assertFalse(action.startswith(("iam:", "sts:", "organizations:")))
                    service, _, name = action.partition(":")
                    self.assertTrue(service in {"s3", "cloudfront", "acm"}, action)
                    self.assertNotIn(name, {"*", "Put*", "Delete*", "Create*", "Update*"})

    def test_any_resource_is_used_only_where_unavoidable(self):
        for role in ROLES:
            for statement in statements(self.resources[role]):
                if "*" in as_list(statement["Resource"]):
                    with self.subTest(role=role, sid=statement["Sid"]):
                        self.assertLessEqual(set(as_list(statement["Action"])), MAY_USE_ANY_RESOURCE)

    def test_plan_role_is_read_only(self):
        for action in actions(self.resources["PlanRole"]):
            with self.subTest(action=action):
                self.assertRegex(action, r"^(s3|cloudfront|acm):(Get|List|Describe)")

    def test_deploy_role_can_only_publish_and_invalidate(self):
        self.assertEqual(actions(self.resources["DeployRole"]), {
            "s3:ListBucket",
            "s3:PutObject",
            "s3:DeleteObject",
            "cloudfront:CreateInvalidation",
            "cloudfront:GetInvalidation",
        })

    def test_changing_a_distribution_requires_the_project_tag(self):
        guarded = {
            "cloudfront:UpdateDistribution",
            "cloudfront:DeleteDistribution",
            "cloudfront:CreateInvalidation",
            "cloudfront:CreateDistribution",
            "acm:RequestCertificate",
            "acm:DeleteCertificate",
        }
        for role in ROLES:
            for statement in statements(self.resources[role]):
                if guarded & set(as_list(statement["Action"])):
                    with self.subTest(role=role, sid=statement["Sid"]):
                        self.assertRegex(str(statement.get("Condition")), r"aws:(Resource|Request)Tag/Project")

    def test_apply_role_can_tag_the_functions_it_creates(self):
        # Provider default tags apply to functions too, so creation fails without these.
        granted = {
            action
            for statement in statements(self.resources["ApplyRole"])
            if "function/${ProjectName}-*" in str(statement["Resource"])
            for action in as_list(statement["Action"])
        }
        self.assertLessEqual(
            {"cloudfront:TagResource", "cloudfront:UntagResource", "cloudfront:ListTagsForResource"}, granted
        )

    def test_functions_are_limited_to_this_project_name(self):
        for role in ROLES:
            for statement in statements(self.resources[role]):
                if any("Function" in a for a in as_list(statement["Action"])):
                    with self.subTest(role=role, sid=statement["Sid"]):
                        for resource in as_list(statement["Resource"]):
                            self.assertTrue(resource["Fn::Sub"].endswith(":function/${ProjectName}-*"))

    def test_state_bucket_is_private_versioned_encrypted_and_kept(self):
        bucket = self.resources["StateBucket"]
        properties = bucket["Properties"]
        self.assertEqual(bucket["DeletionPolicy"], "Retain")
        self.assertEqual(bucket["UpdateReplacePolicy"], "Retain")
        self.assertEqual(properties["VersioningConfiguration"]["Status"], "Enabled")
        self.assertTrue(all(properties["PublicAccessBlockConfiguration"].values()))
        self.assertEqual(len(properties["PublicAccessBlockConfiguration"]), 4)
        encryption = properties["BucketEncryption"]["ServerSideEncryptionConfiguration"][0]
        self.assertEqual(encryption["ServerSideEncryptionByDefault"]["SSEAlgorithm"], "AES256")
        self.assertTrue(properties["LifecycleConfiguration"]["Rules"])

    def test_state_bucket_denies_plain_http(self):
        document = self.resources["StateBucketPolicy"]["Properties"]["PolicyDocument"]
        self.assertTrue(any(
            s["Effect"] == "Deny" and s["Condition"]["Bool"]["aws:SecureTransport"] == "false"
            for s in document["Statement"]
        ))

    def test_no_account_id_is_written_in_the_template(self):
        self.assertIsNone(re.search(r"(?<!\d)\d{12}(?!\d)", str(self.template)))


if __name__ == "__main__":
    unittest.main()
