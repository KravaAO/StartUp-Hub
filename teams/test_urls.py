
from django.urls import include, path

urlpatterns = [
    path("accounts/", include("accounts.urls")),
    path("", include("teams.urls")),
    path("projects/", include("projects.urls")),
]
