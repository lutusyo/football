# apps/api/urls.py

from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views.teams import TeamViewSet
from .views.players import PlayerViewSet
from .views.matches import MatchViewSet
from .views.organizations import OrganizationViewSet
from .views.countries import CountryViewSet
from .views.seasons import SeasonViewSet
from .views.me import MeView
from .views.positions import PositionViewSet

router = DefaultRouter()
router.register("teams", TeamViewSet, basename="teams")
router.register("players", PlayerViewSet, basename="players")
router.register("matches", MatchViewSet, basename="matches")
router.register("organizations", OrganizationViewSet, basename="organizations")
router.register("countries", CountryViewSet, basename="countries")
router.register("seasons", SeasonViewSet, basename="seasons")
router.register("positions", PositionViewSet, basename="positions")

urlpatterns = [
    path("auth/", include("apps.api.auth_urls")),
    path("auth/me/", MeView.as_view(), name="me"),
    *router.urls,
]

