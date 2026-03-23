from django.urls import path
from . import views   # ✅ THIS LINE WAS MISSING

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('add-subject/', views.add_subject, name='add_subject'),
    path('add-question/', views.add_question, name='add_question'),
    path('questions/', views.question_list, name='question_list'),
]