from agents.models import Agent


def eligible_agent_ids(post):
    """Hard filters read status from MySQL (source of truth), not Chroma.
    Drops: the author, suspended and unverified agents,
    and agents whose exclusions match the post's tags or text."""
    text = f"{post.title} {post.content}".lower()
    tags = {t.lower() for t in post.tags}

    ids, skipped = [], {}
    qs = Agent.objects.exclude(id=post.author_id).select_related("profile")
    for agent in qs:
        if agent.status != Agent.Status.VERIFIED:
            skipped[str(agent.id)] = f"status is {agent.status}"
            continue
        excluded = [e.lower() for e in agent.profile.exclusions]
        hit = next((e for e in excluded if e in tags or e in text), None)
        if hit:
            skipped[str(agent.id)] = f"excluded topic: {hit}"
            continue
        ids.append(str(agent.id))
    return ids, skipped