from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from main.media_views import serve_media_range

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('main.urls')),
]

if settings.DEBUG:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve_media_range),
    ]
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
