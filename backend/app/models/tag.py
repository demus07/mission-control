from sqlmodel import SQLModel


class Tag(SQLModel):
    name: str
