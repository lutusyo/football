# apps/api/views/teams.py

from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.viewsets import ModelViewSet
from apps.football.models import Team
from ..serializers.teams import TeamSerializer


class TeamViewSet(ModelViewSet):
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Team.objects.filter(
            organization__memberships__user=self.request.user,
            organization__memberships__is_active=True,
        ).distinct()

    def perform_create(self, serializer):
        organization = serializer.validated_data["organization"]
        allowed = self.request.user.memberships.filter(
            organization=organization,
            is_active=True,
            role__in=["OWNER", "ADMIN"],
        ).exists()

        if not allowed:
            raise PermissionDenied("You cannot create teams for this organization.")

        serializer.save()
