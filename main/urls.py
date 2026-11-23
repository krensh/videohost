from django.urls import path
from . import views

urlpatterns = [
    path('', views.intro, name='intro'),
    path('catalog/', views.index, name='index'),
    path('watch/<int:video_id>/', views.watch, name='watch'),
    path('shop/', views.shop, name='shop'),
    
    path('pay/<slug:item_slug>/', views.create_payment, name='create_payment'),
    path('webhook/yookassa/', views.yookassa_webhook, name='yookassa_webhook'),

    path('api/tsundere/status/', views.api_check_status, name='api_tsundere_status'),
    path('api/tsundere/answer/', views.api_submit_answer, name='api_tsundere_answer'),
]

