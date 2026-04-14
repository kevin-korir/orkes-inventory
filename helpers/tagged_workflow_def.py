from typing import List

from conductor.client.http.models import TaskDef, WorkflowDef
from conductor.client.orkes.models.metadata_tag import MetadataTag

from helpers.tag_validator import validate
from inventory.tags import tag_descriptors


class TaggedWorkflowDef(WorkflowDef):
    def __init__(self, tags: List[MetadataTag], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.tags = tags or []

    def has_valid_tags(self) -> List[str]:
        return validate(self.tags, tag_descriptors)


class TaggedTaskDef(TaskDef):
    def __init__(self, tags: List[MetadataTag], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.tags = tags or []

    def has_valid_tags(self) -> List[str]:
        return validate(self.tags, tag_descriptors)
