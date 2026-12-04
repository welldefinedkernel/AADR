from typing import Literal

from pydantic import BaseModel, SerializeAsAny

from aadr.graph_storage.model.base_node import BaseNode


class Edge(BaseModel):
    relationship: Literal["CONTAINS", "HAS_METHOD", "HAS_FIELD", "INHERITS", "USES"]
    source: SerializeAsAny[BaseNode]
    target: SerializeAsAny[BaseNode]
