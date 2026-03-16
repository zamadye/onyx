from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from dataclasses import field
from dataclasses import fields
from typing import Any

from onyx.db.enums import HookFailStrategy
from onyx.db.enums import HookPoint

_REQUIRED_CONSTANT_FIELDS = frozenset(
    {
        "hook_point",
        "display_name",
        "description",
        "default_timeout_seconds",
        "fail_hard_description",
    }
)


@dataclass(frozen=True)
class HookPointSpec(ABC):
    """Static metadata and contract for a pipeline hook point.

    Each hook point is a concrete subclass of this class. Onyx engineers
    own these definitions — customers never touch this code.

    Instances are registered in onyx.hooks.registry.REGISTRY and served
    via GET /api/admin/hook-points.

    Convention for concrete subclasses: declare all class-specific constant fields
    with field(init=False, default=...) to prevent them from being overridden at
    construction time and corrupting the registry contract.
    """

    hook_point: HookPoint
    display_name: str
    description: str
    default_timeout_seconds: float
    fail_hard_description: str
    docs_url: str | None = None
    default_fail_strategy: HookFailStrategy = field(default=HookFailStrategy.HARD)

    def __post_init__(self) -> None:
        init_fields = {f.name for f in fields(self) if f.init}
        violating = _REQUIRED_CONSTANT_FIELDS & init_fields
        if violating:
            raise TypeError(
                f"{type(self).__name__} must declare {sorted(violating)} with "
                "field(init=False, default=...) to prevent callers from overriding them."
            )

    @property
    @abstractmethod
    def input_schema(self) -> dict[str, Any]:
        """JSON schema describing the request payload sent to the customer's endpoint."""

    @property
    @abstractmethod
    def output_schema(self) -> dict[str, Any]:
        """JSON schema describing the expected response from the customer's endpoint."""
