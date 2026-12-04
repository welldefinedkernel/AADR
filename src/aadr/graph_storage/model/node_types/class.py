from aadr.graph_storage.model.base_node import BaseNode


class ClassNode(BaseNode):
    signature: str
    code: str