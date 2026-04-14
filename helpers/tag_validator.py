from typing import List

from conductor.client.orkes.models.metadata_tag import MetadataTag


def validate(tags: List[MetadataTag], descriptors):
    errors = []
    tag_dict = {tag.key: tag.value for tag in tags}

    for key, descriptor in descriptors.items():
        mandatory = descriptor.get("mandatory", False)
        valid_values = descriptor.get("values", [])

        if mandatory and key not in tag_dict:
            errors.append(f"{key} is missing")
        elif key in tag_dict and valid_values and tag_dict[key] not in valid_values:
            errors.append(f"{key} has unexpected value: {tag_dict[key]}")

    return errors
