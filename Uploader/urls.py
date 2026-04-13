from django.urls import path
from . import views

app_name = 'uploader'

urlpatterns = [
    # Job list (home of this app)
    path('jobs/',                        views.job_list,         name='job_list'),

    # Step 1 — upload form
    path('upload/',                 views.upload_start,     name='upload_start'),

    # Step 2 — parsing progress page + AJAX status endpoint
    path('<int:job_id>/parsing/',   views.job_parsing,      name='job_parsing'),
    path('<int:job_id>/status/',    views.job_status_api,   name='job_status_api'),

    # Step 3 — review & edit
    path('<int:job_id>/review/',    views.job_review,       name='job_review'),

    # Step 4 — import (POST only)
    path('<int:job_id>/import/',    views.job_import,       name='job_import'),

    # Step 5 — done
    path('<int:job_id>/done/',      views.job_done,         name='job_done'),

    # Delete
    path('<int:job_id>/delete/',    views.job_delete,       name='job_delete'),
]
