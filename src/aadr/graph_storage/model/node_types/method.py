from pydantic import ConfigDict, Field

from aadr.graph_storage.model.base_node import BaseNode


class MethodNode(BaseNode):
    model_config = ConfigDict(validate_by_name=True, serialize_by_alias=True)

    class_: str = Field(alias="class")
    code: str
    signature: str