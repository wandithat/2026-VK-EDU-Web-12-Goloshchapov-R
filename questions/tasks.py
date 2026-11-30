import logging

import requests
from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.template.loader import render_to_string

from .models import Answer
from .sidebar import (
    BEST_MEMBERS_CACHE_KEY,
    POPULAR_TAGS_CACHE_KEY,
    SIDEBAR_CACHE_TIMEOUT,
    calculate_best_member_ids,
    calculate_popular_tag_ids,
)

logger = logging.getLogger(__name__)


@shared_task
def refresh_popular_tags():
    ids = calculate_popular_tag_ids()
    cache.set(POPULAR_TAGS_CACHE_KEY, ids, SIDEBAR_CACHE_TIMEOUT)
    return len(ids)


@shared_task
def refresh_best_members():
    ids = calculate_best_member_ids()
    cache.set(BEST_MEMBERS_CACHE_KEY, ids, SIDEBAR_CACHE_TIMEOUT)
    return len(ids)


@shared_task(
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    retry_kwargs={'max_retries': 5},
)
def publish_new_answer(answer_id):
    answer = (
        Answer.objects
        .select_related('author', 'question', 'author__profile')
        .filter(pk=answer_id)
        .first()
    )
    if answer is None:
        return False

    # Reuse the annotated queryset so the live-rendered rating matches page HTML.
    answer = Answer.objects.for_question(answer.question).filter(pk=answer_id).first()
    answer.liked = False
    answer.disliked = False
    html = render_to_string(
        'questions/includes/realtime_answer.html',
        {'answer': answer},
    )
    ordered_ids = list(Answer.objects.filter(question=answer.question).order_by('created_at', 'id').values_list('id', flat=True))
    answer_position = ordered_ids.index(answer.pk) + 1
    answer_page = (answer_position + 4) // 5
    response = requests.post(
        settings.CENTRIFUGO_URL,
        json={
            'method': 'publish',
            'params': {
                'channel': f'question:{answer.question_id}',
                'data': {
                    'type': 'new_answer',
                    'answer_id': answer.pk,
                    'html': html,
                    'answer_position': answer_position,
                    'page_number': answer_page,
                    'total_count': len(ordered_ids),
                },
            },
        },
        headers={'Authorization': f'apikey {settings.CENTRIFUGO_API_KEY}'},
        timeout=5,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get('error'):
        raise requests.RequestException(payload['error'])
    return True


@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={'max_retries': 3},
)
def email_question_author(answer_id):
    answer = (
        Answer.objects
        .select_related('author', 'question', 'question__author')
        .filter(pk=answer_id)
        .first()
    )
    if answer is None:
        return False

    question_author = answer.question.author
    if not question_author.email or question_author.pk == answer.author_id:
        return False

    send_mail(
        subject=f'Новый ответ на ваш вопрос: {answer.question.title}',
        message=(
            f'Пользователь {answer.author.get_username()} ответил на ваш вопрос.\n\n'
            f'{answer.text}\n\n'
            f'Открыть вопрос: {settings.PUBLIC_BASE_URL}/question/{answer.question_id}/'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[question_author.email],
        fail_silently=False,
    )
    return True
