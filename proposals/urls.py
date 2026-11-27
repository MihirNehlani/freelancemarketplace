from django.urls import path
from . import views

app_name = 'proposals'

urlpatterns = [
    path('submit/', views.submit_proposal, name='submit_proposal'),
    path('<int:proposal_id>/status/', views.update_proposal_status, name='update_status'),
]
