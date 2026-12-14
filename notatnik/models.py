from dataclasses import dataclass


# one note from the table notes
@dataclass(frozen=True)
class Note:
    id: int
    title: str
    content: str
    created_at: str
    updated_at: str


# one result from the model, kept apart from the text written by the user
@dataclass(frozen=True)
class AiResult:
    id: int
    note_id: int
    kind: str
    content: str
    model: str
    created_at: str