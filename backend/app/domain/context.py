from pydantic import BaseModel


class SourceContext(BaseModel):
    """Structured description of what a source node is about.

    Filled in upstream (source discovery / matching) and consumed by Phase E,
    which compares the origin context against the current context. Never
    carries a verdict.
    """

    date: str | None = None
    location: str | None = None
    event: str | None = None
    caption: str | None = None
    publisher: str | None = None
    photographer: str | None = None
