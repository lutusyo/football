# apps/api/serializers/teams.py

from rest_framework import serializers
from apps.football.models.team import Team

class TeamSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)


    class Meta:
        model = Team
        fields = ["id", "organization", "organization_name", "name", "short_name", "category", "age_group"]