from django.contrib import admin
from django.urls import include, path

from applications.urls import api_urlpatterns, demo_urlpatterns

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(api_urlpatterns)),
    path("demo/", include(demo_urlpatterns)),
]
