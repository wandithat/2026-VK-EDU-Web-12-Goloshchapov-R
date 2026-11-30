import calendar
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Case, Count, IntegerField, Sum, Value, When
from django.utils import timezone

from .models import AnswerLike, QuestionLike, Tag


POPULAR_TAGS_CACHE_KEY = 'sidebar:popular_tags'
BEST_MEMBERS_CACHE_KEY = 'sidebar:best_members'
SIDEBAR_CACHE_TIMEOUT = 60 * 60


def calculate_popular_tag_ids():
    now = timezone.now()
    month = now.month - 3
    year = now.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    day = min(now.day, calendar.monthrange(year, month)[1])
    cutoff = now.replace(year=year, month=month, day=day)
    return list(
        Tag.objects
        .filter(questions__created_at__gte=cutoff)
        .annotate(question_count=Count('questions', distinct=True))
        .order_by('-question_count', 'name')
        .values_list('pk', flat=True)[:10]
    )


def calculate_best_member_ids():
    cutoff = timezone.now() - timedelta(days=7)
    score_expression = Sum(
        Case(
            When(is_positive=True, then=Value(1)),
            default=Value(-1),
            output_field=IntegerField(),
        )
    )
    scores = {}

    question_scores = (
        QuestionLike.objects
        .filter(question__created_at__gte=cutoff)
        .values('question__author_id')
        .annotate(score=score_expression)
    )
    for row in question_scores:
        user_id = row['question__author_id']
        scores[user_id] = scores.get(user_id, 0) + (row['score'] or 0)

    answer_scores = (
        AnswerLike.objects
        .filter(answer__created_at__gte=cutoff)
        .values('answer__author_id')
        .annotate(score=score_expression)
    )
    for row in answer_scores:
        user_id = row['answer__author_id']
        scores[user_id] = scores.get(user_id, 0) + (row['score'] or 0)

    ranked_ids = sorted(scores, key=lambda user_id: (-scores[user_id], user_id))
    return ranked_ids[:10]


def get_popular_tags():
    from django.core.cache import cache

    try:
        ids = cache.get(POPULAR_TAGS_CACHE_KEY)
    except Exception:
        ids = None
    if ids is None:
        ids = calculate_popular_tag_ids()
        try:
            cache.set(POPULAR_TAGS_CACHE_KEY, ids, SIDEBAR_CACHE_TIMEOUT)
        except Exception:
            pass
    tags = Tag.objects.filter(pk__in=ids)
    by_id = {tag.pk: tag for tag in tags}
    return [by_id[tag_id] for tag_id in ids if tag_id in by_id]


def get_best_members():
    from django.core.cache import cache

    try:
        ids = cache.get(BEST_MEMBERS_CACHE_KEY)
    except Exception:
        ids = None
    if ids is None:
        ids = calculate_best_member_ids()
        try:
            cache.set(BEST_MEMBERS_CACHE_KEY, ids, SIDEBAR_CACHE_TIMEOUT)
        except Exception:
            pass
    User = get_user_model()
    users = User.objects.filter(pk__in=ids).select_related('profile')
    by_id = {user.pk: user for user in users}
    return [by_id[user_id] for user_id in ids if user_id in by_id]
