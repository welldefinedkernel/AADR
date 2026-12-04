from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from aadr.graph_storage.model.edge import Edge


class Graph(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    edges: list[Edge] = Field(default_factory=list)
