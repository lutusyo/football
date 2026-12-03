from rest_framework import serializers
from apps.reference.models.position import Position

class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ["id", "name", "short_name", "line", "side", "display_order"]