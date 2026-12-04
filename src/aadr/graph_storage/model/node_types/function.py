from aadr.graph_storage.model.base_node import BaseNode


class FunctionNode(BaseNode):
    code: str
    signature: str