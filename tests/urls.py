from django.urls import path
from . import views

urlpatterns = [
    path('tests/', views.test_list, name='test_list'),
    path('start/<int:test_id>/', views.start_test, name='start_test'),
    path('attempt/', views.attempt_test, name='attempt_test'),
    path('submit/', views.submit_test, name='submit_test'),
    path('history/', views.test_history, name='test_history'),
]