function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener('DOMContentLoaded', () => {
    const box = document.getElementById('tsundere-box');
    const bubble = document.getElementById('tsundere-bubble');
    const poll = document.getElementById('tsundere-poll');

    if (!box) return;

        // Массив фраз
    const cornerPhrases = [
        "Хмф!",
        "Не мешай смотреть!",
        "Я всё вижу...",
        "Скучно...",
        "Ты ещё здесь?",
        "Бака!",
        "Н-не думай, что я жду тебя!",
        "Я тут просто так сижу.",
        "Смотри уже быстрее...",
        "Эй, не игнорируй меня!",
        "У тебя странный вкус в аниме.",
        "Хочешь конфетку..?"
    ];

    let currentPhrase = '';
    let isAnswering = false;

    const showPoll = async () => {
        if (!poll.hidden) return;

        try {
            const response = await fetch('/api/tsundere/status/');
            const data = await response.json();

            if (!data.can_show) return;

            currentPhrase = data.phrase || 'Я тебе нравлюсь?';
            isAnswering = false;

            box.classList.remove('in-corner');
            box.classList.add('in-center');
            bubble.textContent = currentPhrase;
            poll.hidden = false;
            document.body.classList.add('darkened');

            document.dispatchEvent(new CustomEvent('tsundere:pause'));
                        const player = document.getElementById('anime-player');
            if (player) player.pause();

        } catch (error) {
            console.error("Ошибка сервера ЦТ:", error);
        }
    };

    const hidePoll = () => {
        poll.hidden = true;
        box.classList.remove('in-center');
        box.classList.add('in-corner');
        const randomPhrase = cornerPhrases[Math.floor(Math.random() * cornerPhrases.length)];
        bubble.textContent = randomPhrase;
        document.body.classList.remove('darkened');

        document.dispatchEvent(new CustomEvent('tsundere:resume'));
                const player = document.getElementById('anime-player');
        if (player) player.play();

        
    };

    poll.querySelectorAll('.poll-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (isAnswering) return;
            isAnswering = true;

            const isYes = btn.dataset.answer === 'yes';
            poll.hidden = true;

            try {
                const res = await fetch('/api/tsundere/answer/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify({
                        question: currentPhrase,
                        answer: isYes
                    })
                });
                const result = await res.json();

                if (result.reply) {
                    bubble.textContent = result.reply;
                    setTimeout(hidePoll, 1500);
                } else {
                    hidePoll();
                }
            } catch (error) {
                hidePoll();
            }
        });
    });

    setInterval(showPoll, 30000);
    window.testTsunderePoll = showPoll;
});
