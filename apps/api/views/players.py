# apps/api/views/players.py

from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet
from apps.football.models import PlayerProfile
from ..serializers.players import PlayerSerializer


class PlayerViewSet(ModelViewSet):
    serializer_class = PlayerSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return PlayerProfile.objects.filter(
            registrations__organization__memberships__user=self.request.user,
            registrations__organization__memberships__is_active=True,
            registrations__is_current=True,
        ).distinct()

    def perform_create(self, serializer):
        serializer.save()
