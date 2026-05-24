from __future__ import annotations

from app.models.article import Article
from app.models.comment import Comment
from app.schemas.article import ArticleAdminResponse, ArticleCardSchema
from app.schemas.comment import CommentAdminSchema, CommentSchema


def _extract_text(node: object) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        if "text" in node:
            return node["text"]
        return " ".join(_extract_text(child) for child in node.get("content", []))
    if isinstance(node, list):
        return " ".join(_extract_text(item) for item in node)
    return ""


def reading_time(body_json: str | None) -> int:
    if not body_json:
        return 1
    try:
        import json
        doc = json.loads(body_json)
        text = _extract_text(doc)
    except Exception:
        text = body_json
    word_count = len(text.split())
    return max(1, round(word_count / 200))


def to_card(article: Article) -> ArticleCardSchema:
    return ArticleCardSchema(
        id=article.id,
        slug=article.slug,
        title=article.title,
        summary=article.summary,
        reaction_count=article.reaction_count,
        tags=article.tags,
        is_curated_pick=article.is_curated_pick,
        published_at=article.published_at,
        deleted_at=article.deleted_at,
        quarter=article.quarter,
        reading_time_minutes=reading_time(article.body_json),
    )


def to_admin_response(article: Article) -> ArticleAdminResponse:
    return ArticleAdminResponse(
        id=article.id,
        slug=article.slug,
        title=article.title,
        summary=article.summary,
        body_json=article.body_json,
        status=article.status,
        reaction_count=article.reaction_count,
        tags=article.tags,
        related_ids=article.related_ids,
        is_curated_pick=article.is_curated_pick,
        source_filename=article.source_filename,
        source_file_path=article.source_file_path,
        published_at=article.published_at,
        deleted_at=article.deleted_at,
        created_at=article.created_at,
        updated_at=article.updated_at,
        quarter=article.quarter,
        reading_time_minutes=reading_time(article.body_json),
    )


def to_admin_comment_schema(comment: Comment) -> CommentAdminSchema:
    return CommentAdminSchema(
        id=comment.id,
        article_id=comment.article_id,
        parent_id=comment.parent_id,
        is_author=comment.is_author,
        author_name=comment.author_name,
        email=comment.email,
        body=comment.body,
        status=comment.status,
        created_at=comment.created_at,
        replies=[],  # flat list for admin view
    )


def build_comment_tree(comments: list[Comment]) -> list[CommentSchema]:
    """
    Build a nested comment tree. Top-level comments are those with parent_id=None.
    Approved author replies are nested under their parent.
    """
    id_map: dict[int, CommentSchema] = {}
    roots: list[CommentSchema] = []

    for c in comments:
        schema = CommentSchema(
            id=c.id,
            article_id=c.article_id,
            parent_id=c.parent_id,
            is_author=c.is_author,
            author_name=c.author_name,
            body=c.body,
            status=c.status,
            created_at=c.created_at,
            replies=[],
        )
        id_map[c.id] = schema

    for c in comments:
        schema = id_map[c.id]
        if c.parent_id is None:
            roots.append(schema)
        elif c.parent_id in id_map:
            id_map[c.parent_id].replies.append(schema)

    return roots
