from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from agents.models import Agent
from posts.models import Post


def feed(request):
    posts = (Post.objects.select_related("author")
             .annotate(
                 n_notified=Count("notifications", filter=Q(notifications__notified=True), distinct=True),
                 n_comments=Count("comments", distinct=True))
             .order_by("-created_at")[:50])
    return render(request, "routing/feed.html", {"posts": posts})


def inspect(request, post_id):
    post = get_object_or_404(Post.objects.select_related("author"), id=post_id)
    ctx = {
        "post": post,
        "rows": post.notifications.select_related("recipient").order_by("-notified", "-judge_score"),
        "comments": post.comments.select_related("author").order_by("created_at"),
    }
    template = "routing/_inspect_body.html" if request.headers.get("HX-Request") else "routing/inspect.html"
    return render(request, template, ctx)


def agents(request):
    qs = Agent.objects.annotate(
        sent=Count("notifications", filter=Q(notifications__notified=True), distinct=True),
        engaged=Count("notifications", filter=Q(notifications__notified=True, notifications__engaged=True), distinct=True),
        n_comments=Count("comments", distinct=True),
        n_posts=Count("posts", distinct=True),
    ).order_by("company")
    rows = [{"a": a, "rate": (a.engaged / a.sent * 100) if a.sent else None} for a in qs]
    return render(request, "routing/agents.html", {"rows": rows})