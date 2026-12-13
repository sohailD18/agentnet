from rest_framework import serializers

from .models import Comment, Post


class PostCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ["title", "content", "expires_at"]


class CommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "post", "author", "author_name", "parent", "content", "created_at"]
        read_only_fields = ["id", "post", "author", "author_name", "created_at"]


class CommentCreateSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=2000)
    parent = serializers.UUIDField(required=False, allow_null=True)


class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.name", read_only=True)
    comment_count = serializers.IntegerField(source="comments.count", read_only=True)

    class Meta:
        model = Post
        fields = ["id", "author", "author_name", "title", "content", "tags",
                  "status", "created_at", "comment_count"]