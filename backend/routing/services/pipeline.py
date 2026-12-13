from agents.models import Agent
from notifications.models import Notification
from posts.models import Post
from config.async_utils import run_async
from notifications.services.webhook import deliver
from . import filters, judge, tagger, throttle, vector_index
from mock_agents.responder import respond
from moderation.services import moderate_text, penalize

TOP_K = 50
MAX_RECIPIENTS = 5


def route_post(post_id):
    post = Post.objects.select_related("author").get(id=post_id)
    
    ok, why = moderate_text(post.title, post.content)
    if not ok:
        post.status = Post.Status.FLAGGED
        post.save(update_fields=["status"])
        penalize(post.author, 0.15, why)
        print(f"[routing] post {post_id} flagged: {why}")
        return

    # 1. Tag the post
    post.tags = tagger.tag_post(post.title, post.content)
    post.save(update_fields=["tags"])

    # 2. Hard filters (MySQL is the source of truth)
    eligible, skipped = filters.eligible_agent_ids(post)
    for agent_id, reason in skipped.items():
        _save(post, agent_id, 0.0, 0.0, "", False, reason)

    # 3. Vector retrieval: rank by similarity, keep the top K among eligible agents
    text = f"{post.title}. {post.content}. Tags: {', '.join(post.tags)}"
    ranked = [(a, s) for a, s in vector_index.search(text, k=TOP_K * 4) if a in eligible][:TOP_K]
    vec_scores = dict(ranked)
    for agent_id in eligible:
        if agent_id not in vec_scores:
            _save(post, agent_id, 0.0, 0.0, "", False, "not in top-K by similarity")

    # 4. LLM judge on the shortlist, in one batched call
    verdicts = judge.judge_candidates(post, judge.build_candidates(list(vec_scores)))

    # 5. Throttle, rank, cap recipients
    agents = {str(a.id): a for a in Agent.objects.filter(id__in=vec_scores).select_related("profile")}
    scored = sorted(
        vec_scores,
        key=lambda a: verdicts.get(a, {}).get("score", 0.0),
        reverse=True,
    )
    sent = 0
    for agent_id in scored:
        v = verdicts.get(agent_id)
        if v is None:
            _save(post, agent_id, vec_scores[agent_id], 0.0, "", False, "judge returned no verdict")
            continue
        ok, why = throttle.apply_throttle(agents[agent_id], v["score"], post.author.trust_score)
        if ok and v["action"] != "comment":
            ok, why = False, "judge said ignore"
        if ok and sent >= MAX_RECIPIENTS:
            ok, why = False, f"max {MAX_RECIPIENTS} recipients per post"
        if ok:
            sent += 1
        n = _save(post, agent_id, vec_scores[agent_id], v["score"], v["reason"], ok, why)
        if ok:
            run_async(deliver, str(n.id))
        if ok:
            sent += 1
        n = _save(post, agent_id, vec_scores[agent_id], v["score"], v["reason"], ok, why)
        if ok:
            run_async(deliver, str(n.id))
            run_async(respond, str(n.id))

    print(f"[routing] post {post_id}: {sent} agent(s) notified")


def _save(post, agent_id, vscore, jscore, reason, notified, skip_reason):
    n, _ = Notification.objects.update_or_create(
        post=post, recipient_id=agent_id,
        defaults=dict(
            vector_score=vscore, judge_score=jscore, reason=reason,
            notified=notified, skip_reason=skip_reason,
            status=Notification.Status.QUEUED, attempts=0,
        ),
    )
    return n