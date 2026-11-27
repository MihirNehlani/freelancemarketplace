from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('create/', views.create_project, name='create_project'),
    path('api/browse/', views.get_projects_api, name='browse_api'),
    path('api/<int:project_id>/proposals/', views.get_project_proposals, name='project_proposals_api'),
]
