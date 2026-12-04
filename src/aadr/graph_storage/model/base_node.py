from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class BaseNode(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    file_path: str
