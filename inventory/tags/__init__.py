from conductor.client.orkes.models.metadata_tag import MetadataTag

tag_descriptors = {
    "EnvironmentType": {
        "mandatory": True,
        "values": ["production", "non-production"],
    },
    "CostCenter": {
        "mandatory": True,
        "values": ["engineering", "cts", "it"],
    },
    "Platform": {
        "mandatory": False,
        "values": ["cf4", "cf2", "hasty", "ai_platform"],
    },
    "EnvironmentName": {
        "mandatory": True,
        "values": ["production", "staging", "development", "uat"],
    },
    "Client": {
        "mandatory": True,
        "values": [
            "internal",
            "demo",
            "infarm",
            "supercell",
            "kynd",
            "compal",
            "ots",
            "relo",
            "aurora",
        ],
    },
    "SubSystem": {
        "mandatory": False,
    },
    "Owner": {
        "mandatory": False,
    },
}

# Environment type tags
ENVIRONMENT_TYPE_PRODUCTION_TAG = MetadataTag(key="EnvironmentType", value="production")
ENVIRONMENT_TYPE_NON_PRODUCTION_TAG = MetadataTag(key="EnvironmentType", value="non-production")

# CostCenter tags (engineering, cts, it)
COST_CENTER_ENGINEERING_TAG = MetadataTag(key="CostCenter", value="engineering")
COST_CENTER_CTS_TAG = MetadataTag(key="CostCenter", value="cts")
COST_CENTER_IT_TAG = MetadataTag(key="CostCenter", value="it")

PLATFORM_CF4_TAG = MetadataTag(key="Platform", value="cf4")
PLATFORM_CF2_TAG = MetadataTag(key="Platform", value="cf2")
PLATFORM_HASTY_TAG = MetadataTag(key="Platform", value="hasty")
PLATFORM_AIP_TAG = MetadataTag(key="Platform", value="ai_platform")

# Environment name tags (production, staging, development, uat)
ENVIRONMENT_NAME_PRODUCTION_TAG = MetadataTag(key="EnvironmentName", value="production")
ENVIRONMENT_NAME_STAGING_TAG = MetadataTag(key="EnvironmentName", value="staging")
ENVIRONMENT_NAME_DEVELOPMENT_TAG = MetadataTag(key="EnvironmentName", value="development")
ENVIRONMENT_NAME_UAT_TAG = MetadataTag(key="EnvironmentName", value="uat")

# Client tags: (e.g. internal, texada, fusion, infarm, etc.)
CLIENT_INTERNAL_TAG = MetadataTag(key="Client", value="internal")
CLIENT_DEMO_TAG = MetadataTag(key="Client", value="demo")
