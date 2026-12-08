"""
URL configuration for InterviewCode project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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

from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from mysite.views import (
    RegistrationViewSet,
    RoomParticipantViewSet,
    RoomViewSet,
    SolutionViewSet,
    TaskViewSet,
    TestCaseViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="users")
router.register(r"rooms", RoomViewSet, basename="rooms")
router.register(r"room_participants", RoomParticipantViewSet, basename="room_participant")
router.register(r"tasks", TaskViewSet, basename="task")
router.register(r"test_cases", TestCaseViewSet, basename="test_case")
router.register(r"solutions", SolutionViewSet, basename="solution")
router.register(r"register", RegistrationViewSet, basename="register")

urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/", include(router.urls)),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("admin/", admin.site.urls),
]

urlpatterns += i18n_patterns(
    path("", TemplateView.as_view(template_name="index.html"), name="index"),
    path("register/", TemplateView.as_view(template_name="register.html"), name="register"),
    path("room/<uuid:uuid>/", TemplateView.as_view(template_name="room.html"), name="room"),
)
