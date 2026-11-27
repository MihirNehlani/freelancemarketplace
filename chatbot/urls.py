from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('api/chat/', views.chat_api, name='chat_api'),
    path('api/generate-project/', views.generate_project_spec_api, name='generate_project_spec_api'),
    path('api/export-pdf/', views.export_project_pdf, name='export_project_pdf'),
]
