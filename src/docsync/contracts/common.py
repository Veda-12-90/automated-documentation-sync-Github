"""Common Pydantic contract configuration."""

from pydantic import ConfigDict

ContractModelConfig = ConfigDict(
    extra="forbid",
    frozen=True,
)
