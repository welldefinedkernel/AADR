from pydantic import BaseModel

class BaseNode(BaseModel):
    name: str
    file_path: str
