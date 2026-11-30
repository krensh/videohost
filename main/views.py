import json
import uuid
import random
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from yookassa import Configuration, Payment
from .models import SessionStatus, Transaction, PollResponse, Anime, Episode

Configuration.account_id = getattr(settings, 'YOOKASSA_SHOP_ID', 'ВАШ_SHOP_ID')
Configuration.secret_key = getattr(settings, 'YOOKASSA_SECRET_KEY', 'ВАШ_SECRET_KEY')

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
    session_key = _get_session_key(request)
    # Проверяем последний неоплаченный заказ при возврате из ЮKassa
    last_tx = Transaction.objects.filter(session_key=session_key, status='pending').last()

    if last_tx:
        try:
            payment_info = Payment.find_one(last_tx.payment_id)
            if payment_info.status == 'succeeded':
                last_tx.status = 'succeeded'
                last_tx.save()

                status_obj, _ = SessionStatus.objects.get_or_create(session_key=session_key)
                status_obj.add_quiet_minutes(last_tx.minutes_reward)
        except Exception:
            pass

    return render(request, 'shop.html')


# --- ОПЛАТА И ВЕБХУК ---

def create_payment(request, item_slug):
    item = SHOP_ITEMS.get(item_slug)
    if not item:
        return redirect('shop')

    session_key = _get_session_key(request)
    idempotence_key = str(uuid.uuid4())

    try:
        # Пытаемся создать реальный тестовый платеж в ЮKassa
        payment = Payment.create({
            "amount": {"value": item['price'], "currency": "RUB"},
            "confirmation": {
                "type": "redirect",
                "return_url": request.build_absolute_uri('/shop/')
            },
            "capture": True,
            "description": f"Покупка: {item['title']}",
            "metadata": {
                "session_key": session_key,
                "minutes": item['minutes']
            }
        }, idempotence_key)

        Transaction.objects.create(
            session_key=session_key,
            payment_id=payment.id,
            item_slug=item_slug,
            amount=item['price'],
            minutes_reward=item['minutes'],
            status='pending'
        )
        return redirect(payment.confirmation.confirmation_url)

    except Exception:
        # Офлайн-страховка: если нет интернета или ключей, засчитываем покупку сразу
        Transaction.objects.create(
            session_key=session_key,
            payment_id=f"local_{idempotence_key}",
            item_slug=item_slug,
            amount=item['price'],
            minutes_reward=item['minutes'],
            status='succeeded'
        )
        status_obj, _ = SessionStatus.objects.get_or_create(session_key=session_key)
        status_obj.add_quiet_minutes(item['minutes'])
        return redirect('shop')


@csrf_exempt
@require_POST
def yookassa_webhook(request):
    try:
        event_json = json.loads(request.body)
        if event_json.get('event') == 'payment.succeeded':
            payment_id = event_json.get('object', {}).get('id')
            transaction = Transaction.objects.filter(payment_id=payment_id, status='pending').first()
            if transaction:
                transaction.status = 'succeeded'
                transaction.save()

                status_obj, _ = SessionStatus.objects.get_or_create(session_key=transaction.session_key)
                status_obj.add_quiet_minutes(transaction.minutes_reward)

        return HttpResponse(status=200)
    except Exception:
        return HttpResponse(status=400)


# --- API ДЛЯ TSUNDERE.JS ---

def api_check_status(request):
    session_key = _get_session_key(request)
    status_obj, _ = SessionStatus.objects.get_or_create(session_key=session_key)
    is_quiet = status_obj.is_quiet

    return JsonResponse({
        'can_show': not is_quiet,
        'phrase': random.choice(TSUNDERE_PHRASES) if not is_quiet else ""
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
