"""Repository mapping configuration with explicit validation."""

from pydantic import BaseModel, ConfigDict, Field


class DocumentationMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_pattern: str = Field(min_length=1)
    documentation_path: str = Field(min_length=1)


class MappingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    mappings: tuple[DocumentationMapping, ...] = ()
