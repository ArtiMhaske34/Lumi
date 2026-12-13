from .store import add_memory, get_memories


def memory_context(user_id: int) -> str:
    memories = get_memories(user_id)
    if not memories:
        return "No long-term memories stored yet."
    return "\n".join(f"- [{m['category']}] {m['memory']}" for m in memories)


def remember(user_id: int, text: str, category: str = "general"):
    if text and len(text.strip()) >= 8:
        if any(m["memory"].casefold() == text.strip()[:1000].casefold() for m in get_memories(user_id, 100)):
            return
        add_memory(user_id, text.strip()[:1000], category)
