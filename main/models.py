from django.db import models
from django.utils import timezone
from datetime import timedelta


class SessionStatus(models.Model):
    session_key = models.CharField("Ключ сессии", max_length=64, unique=True)
    quiet_until = models.DateTimeField("Откуп действует до", default=timezone.now)

    @property
    def is_quiet(self):
        return timezone.now() < self.quiet_until

    def add_quiet_minutes(self, minutes):
        now = timezone.now()
        if self.quiet_until > now:
            self.quiet_until += timedelta(minutes=minutes)
        else:
            self.quiet_until = now + timedelta(minutes=minutes)
        self.save()


class Transaction(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Ожидает оплаты'),
        ('succeeded', 'Оплачено'),
        ('canceled', 'Отменено'),
    )
    session_key = models.CharField("Ключ сессии", max_length=64)
    payment_id = models.CharField("ID платежа ЮKassa", max_length=100, unique=True)
    item_slug = models.CharField("Товар", max_length=50)
    amount = models.DecimalField("Сумма", max_digits=10, decimal_places=2)
    minutes_reward = models.PositiveIntegerField("Минут тишины", default=5)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)


class PollResponse(models.Model):
    session_key = models.CharField(max_length=64, blank=True, null=True)
    question_text = models.CharField("Вопрос ЦТ", max_length=255)
    answer = models.BooleanField("Ответ (True=Да, False=Нет)")
    created_at = models.DateTimeField(auto_now_add=True)

    
class Anime(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    poster = models.ImageField(upload_to='posters/', blank=True, null=True)

    def __str__(self):
        return self.title


class Episode(models.Model):
    anime = models.ForeignKey(Anime, on_delete=models.CASCADE, related_name='episodes')
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=255, blank=True)
    video = models.FileField(upload_to='episodes/')

    class Meta:
        ordering = ['number']

    def __str__(self):
        return f'{self.anime.title} — Серия {self.number}'