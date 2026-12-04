from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, SerializeAsAny

from aadr.graph_storage.model.base_node import BaseNode


class Edge(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    relationship: Literal["CONTAINS", "HAS_METHOD", "HAS_FIELD", "INHERITS", "USES"]
    source: SerializeAsAny[BaseNode]
    target: SerializeAsAny[BaseNode]
