from pydantic import BaseModel, Field

from aadr.graph_storage.model.edge import Edge


class Graph(BaseModel):
    edges: list[Edge] = Field(default_factory=list)
