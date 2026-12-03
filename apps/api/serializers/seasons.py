
from rest_framework import serializers
from apps.football.models.season import Season

class SeasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Season
        fields = ["id", "name", "start_date", "end_date", "is_current"]
