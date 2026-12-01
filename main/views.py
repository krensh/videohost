import json
import uuid
import random
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.utils import timezone
from .models import SessionStatus, Transaction, PollResponse, Anime, Episode

SHOP_ITEMS = {
    'nice-gift': {'title': 'Коробка конфет', 'price': '100.00', 'minutes': 5},
    'simple-gift': {'title': 'Скромный сувенир', 'price': '50.00', 'minutes': 2},
    'vip-pass': {'title': 'Билет в спа-салон', 'price': '500.00', 'minutes': 10},
}

TSUNDERE_PHRASES = [
    "Я тебе нравлюсь?",
    "Н-не подумай, что я за тобой слежу! Просто скажи, тебе нравится видео?",
    "Хмф! Мог бы и поблагодарить за то, что я не мешаю!",
    "Тебе ведь не скучно без меня, правда? Отвечай быстро!",
    "Эй! Ты вообще смотришь или спишь?!",
    "Я тут стараюсь, а ты даже не смотришь в мою сторону!",
    "Скажи, что я лучше этого аниме!",
    "Ты сейчас думаешь обо мне? Признавайся!",
    "У тебя есть 3 секунды, чтобы ответить, иначе обижусь!"
]

REPLIES_YES = [
    "Д-даже не думай, что я обрадовалась!",
    "Х-хм, ну ладно, так уж и быть...",
    "Я знала, что ты ответишь именно так!"
]

REPLIES_NO = [
    "Б-бака! Я так и знала!",
    "Что?! Да как ты смеешь!",
    "Вот и сиди тогда один со своим аниме!"
]


def _get_session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


# --- СТРАНИЦЫ ---

def intro(request):
    return render(request, 'intro.html')


def index(request):
    animes = Anime.objects.all()
    return render(request, 'index.html', {'animes': animes})


def watch(request, video_id):
    anime = get_object_or_404(Anime, id=video_id)
    episodes = anime.episodes.all()
    ep_num = request.GET.get('ep')
    if ep_num:
        current_episode = episodes.filter(number=ep_num).first()
    else:
        current_episode = episodes.first()

    return render(request, 'watch.html', {
        'anime': anime,
        'episodes': episodes,
        'current_episode': current_episode,
    })


def shop(request):
    return render(request, 'shop.html')


# --- ПОКУПКА МИНУТ СПОКОЙСТВИЯ ---

def create_payment(request, item_slug):
    item = SHOP_ITEMS.get(item_slug)
    if not item:
        return redirect('shop')

    session_key = _get_session_key(request)

    Transaction.objects.create(
        session_key=session_key,
        payment_id=f"order_{uuid.uuid4().hex[:12]}",
        item_slug=item_slug,
        amount=item['price'],
        minutes_reward=item['minutes'],
        status='succeeded'
    )

    status_obj, _ = SessionStatus.objects.get_or_create(session_key=session_key)
    status_obj.add_quiet_minutes(item['minutes'])

    messages.success(
        request,
        f"Вы купили «{item['title']}»! ЦТ не будет беспокоить вас ещё {item['minutes']} мин."
    )
    return redirect('shop')


# --- API ДЛЯ TSUNDERE.JS ---

def api_check_status(request):
    session_key = _get_session_key(request)
    status_obj, _ = SessionStatus.objects.get_or_create(session_key=session_key)
    is_quiet = status_obj.is_quiet

    remaining_seconds = 0
    if is_quiet:
        remaining_seconds = max(0, int((status_obj.quiet_until - timezone.now()).total_seconds()))

    return JsonResponse({
        'can_show': not is_quiet,
        'phrase': random.choice(TSUNDERE_PHRASES) if not is_quiet else "",
        'remaining_seconds': remaining_seconds
    })


@require_POST
def api_submit_answer(request):
    try:
        data = json.loads(request.body)
        answer = bool(data.get('answer'))
        question = data.get('question', '')
        session_key = _get_session_key(request)

        PollResponse.objects.create(
            session_key=session_key,
            question_text=question,
            answer=answer
        )

        if answer:
            reply = random.choice(REPLIES_YES)
        else:
            reply = random.choice(REPLIES_NO)

        return JsonResponse({'status': 'ok', 'reply': reply})
    except Exception:
        return JsonResponse({'status': 'error'}, status=400)
