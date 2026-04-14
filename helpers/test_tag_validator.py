import unittest

from conductor.client.orkes.models.metadata_tag import MetadataTag
from tag_validator import validate


class TagValidatior(unittest.TestCase):
    def test_missing_mandatory_tag(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": True, "values": ["cost-center-1", "cost-center-2"]},
        }
        tags = [MetadataTag(key="EnvironmentType", value="production")]
        self.assertEqual(validate(tags, descriptors), ["CostCenter is missing"])

    def test_missing_mandatory_tags(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": True, "values": ["cost-center-1", "cost-center-2"]},
        }
        tags = []
        self.assertEqual(
            validate(tags, descriptors), ["EnvironmentType is missing", "CostCenter is missing"]
        )

    def test_mandatory_tags_present(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": True, "values": ["cost-center-1", "cost-center-2"]},
        }
        tags = [
            MetadataTag(key="EnvironmentType", value="production"),
            MetadataTag(key="CostCenter", value="cost-center-1"),
        ]
        self.assertEqual(validate(tags, descriptors), [])

    def test_mandatory_tags_unexpected_value(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
        }
        tags = [
            MetadataTag(key="EnvironmentType", value="invalid_value"),
        ]
        self.assertEqual(
            validate(tags, descriptors), ["EnvironmentType has unexpected value: invalid_value"]
        )

    def test_optional_tags_unexpected_value(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": False, "values": ["cost-center-1", "cost-center-2"]},
        }
        tags = [
            MetadataTag(key="EnvironmentType", value="production"),
            MetadataTag(key="CostCenter", value="invalid_value"),
        ]
        self.assertEqual(
            validate(tags, descriptors), ["CostCenter has unexpected value: invalid_value"]
        )

    def test_optional_tags_with_open_value(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": False, "values": []},
        }
        tags = [
            MetadataTag(key="EnvironmentType", value="production"),
            MetadataTag(key="CostCenter", value="any_value"),
        ]
        self.assertEqual(validate(tags, descriptors), [])

    def test_mandatory_tags_with_open_value(self):
        descriptors = {
            "EnvironmentType": {
                "mandatory": True,
                "values": ["production", "staging", "development"],
            },
            "CostCenter": {"mandatory": True, "values": []},
        }
        tags = [
            MetadataTag(key="EnvironmentType", value="production"),
            MetadataTag(key="CostCenter", value="any_value"),
        ]
        self.assertEqual(validate(tags, descriptors), [])


if __name__ == "__main__":
    unittest.main()
