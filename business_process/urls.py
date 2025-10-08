from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('tasks/', include('tasks.urls')),
    path('partners/', include('partners.urls')),
    path('wallet/', include('wallet.urls')),
    path('dashboard/', include('dashboard.urls')),  # Only ONE dashboard include
    path('api/', include('api.urls')),
    path('reports/', include('reports.urls')),
    
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),  # Redirect root to dashboard
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)