from enum import Enum
from typing import List, Optional

from conductor.client.workflow.task.human_task import AssignmentCompletionStrategy
from conductor.client.workflow.task.task import TaskInterface
from conductor.client.workflow.task.task_type import TaskType


class AssigneeUserType(str, Enum):
    EXTERNAL_GROUP = ("EXTERNAL_GROUP",)
    EXTERNAL_USER = ("EXTERNAL_USER",)
    CONDUCTOR_USER = ("CONDUCTOR_USER",)
    CONDUCTOR_GROUP = ("CONDUCTOR_GROUP",)

    def __str__(self) -> str:
        return self.name


class Assignment:
    def __init__(self, user: str, user_type: AssigneeUserType, sla_minutes: int = 0):
        self.user = user
        self.user_type = user_type
        self.sla_minutes = sla_minutes


class CustomHumanTask(TaskInterface):
    def __init__(
        self,
        task_ref_name: str,
        display_name: Optional[str] = None,
        form_template: Optional[str] = None,
        form_version: int = 0,
        assignment_completion_strategy: AssignmentCompletionStrategy = AssignmentCompletionStrategy.LEAVE_OPEN,
        assignments: Optional[List[Assignment]] = None,
    ):
        super().__init__(task_reference_name=task_ref_name, task_type=TaskType.HUMAN)
        assignees = []
        for assignment in assignments or []:
            assignees.append(
                {
                    "assignee": {"user": assignment.user, "userType": assignment.user_type},
                    "slaMinutes": assignment.sla_minutes,
                }
            )
        self.input_parameters.update(
            {
                "__humanTaskDefinition": {
                    "assignmentCompletionStrategy": assignment_completion_strategy.name,
                    "displayName": display_name,
                    "userFormTemplate": {"name": form_template, "version": form_version},
                    "assignments": assignees,
                }
            }
        )
