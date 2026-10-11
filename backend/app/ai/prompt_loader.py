from functools import lru_cache
from pathlib import Path
from string import Template

PROMPT_DIR = Path(__file__).parent / "prompts"


@lru_cache
def _read(name: str) -> str:
    return (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8")


def render_prompt(name: str, **values: object) -> str:
    """Render prompts/<name>.txt. Unknown placeholders raise, so typos fail loudly."""
    values = {"safety": _read("_safety").strip(), **{k: str(v) for k, v in values.items()}}
    return Template(_read(name)).substitute(values)
