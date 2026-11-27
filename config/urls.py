"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path, resolve, Resolver404
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from django.shortcuts import redirect


def catch_all_redirect(request):
    path = request.path
    if not path.endswith('/'):
        try:
            match = resolve(path + '/')
            if match.func != catch_all_redirect:
                query_string = request.META.get('QUERY_STRING')
                redirect_url = path + '/'
                if query_string:
                    redirect_url += f'?{query_string}'
                return redirect(redirect_url, permanent=False)
        except Resolver404:
            pass
    return redirect('/', permanent=False)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('projects/', include('projects.urls', namespace='projects')),
    path('proposals/', include('proposals.urls', namespace='proposals')),
    path('chatbot/', include('chatbot.urls', namespace='chatbot')),
    path('chat/', include('chat.urls', namespace='chat')),
    path('meetings/', include('meetings.urls', namespace='meetings')),
    path('api/ai/', include('ai.urls', namespace='ai')),
    path('payments/', include('payments.urls', namespace='payments')),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    path("", include("dashboard.urls")),
    
    # Catch-all redirect to homepage for invalid/wrong URLs
    re_path(r'^.*$', catch_all_redirect),
]


if settings.DEBUG:
    urlpatterns = static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) + urlpatterns