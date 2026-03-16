from dataclasses import dataclass
from dataclasses import field
from typing import Any

from onyx.db.enums import HookPoint
from onyx.hooks.points.base import HookPointSpec


@dataclass(frozen=True)
class DocumentIngestionSpec(HookPointSpec):
    """Hook point that runs during document ingestion.

    # TODO(@Bo-Onyx): define call site, input/output schema, and timeout budget.
    """

    hook_point: HookPoint = field(init=False, default=HookPoint.DOCUMENT_INGESTION)
    display_name: str = field(init=False, default="Document Ingestion")
    description: str = field(
        init=False,
        default="Runs during document ingestion. Allows filtering or transforming documents before indexing.",
    )
    default_timeout_seconds: float = field(init=False, default=30.0)
    fail_hard_description: str = field(
        init=False,
        default="The document will not be indexed.",
    )

    @property
    def input_schema(self) -> dict[str, Any]:
        # TODO(@Bo-Onyx): define input schema
        return {"type": "object", "properties": {}}

    @property
    def output_schema(self) -> dict[str, Any]:
        # TODO(@Bo-Onyx): define output schema
        return {"type": "object", "properties": {}}
