#apps/api/serializers/matches.py

from rest_framework import serializers

from apps.matches.models import Match
from apps.football.models.competition import TeamCompetitionEntry


class MatchSerializer(serializers.ModelSerializer):

    organizing_organization_name = serializers.CharField(
        source="organizing_organization.name",
        read_only=True,
    )

    home_team_name = serializers.CharField(
        source="home_team.name",
        read_only=True,
    )

    away_team_name = serializers.CharField(
        source="away_team.name",
        read_only=True,
    )

    competition_name = serializers.CharField(
        source="competition_season.competition.name",
        read_only=True,
    )

    season_name = serializers.CharField(
        source="competition_season.season.name",
        read_only=True,
    )

    venue_name = serializers.CharField(
        source="venue.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Match

        fields = [
            "id",
            "organizing_organization",
            "organizing_organization_name",
            "competition_season",
            "competition_name",
            "season_name",
            "home_team",
            "home_team_name",
            "away_team",
            "away_team_name",
            "venue",
            "venue_name",
            "matchday",
            "kickoff",
            "agreement_status",
            "proposed_by",
            "last_responded_by",
            "last_responded_at",
            "status",
            "home_score",
            "away_score",
            "attendance",
            "notes",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "agreement_status",
            "proposed_by",
            "last_responded_by",
            "last_responded_at",
            "status",
            "home_score",
            "away_score",
            "attendance",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        home_team = attrs.get(
            "home_team",
            getattr(self.instance, "home_team", None),
        )

        away_team = attrs.get(
            "away_team",
            getattr(self.instance, "away_team", None),
        )

        competition_season = attrs.get(
            "competition_season",
            getattr(self.instance, "competition_season", None),
        )

        organizing_organization = attrs.get(
            "organizing_organization",
            getattr(self.instance, "organizing_organization", None),
        )

        venue = attrs.get(
            "venue",
            getattr(self.instance, "venue", None),
        )

        if not all([
            home_team,
            away_team,
            competition_season,
            organizing_organization,
        ]):
            raise serializers.ValidationError(
                "Home team, away team, competition season and "
                "organizing organization are required."
            )

        if home_team.pk == away_team.pk:
            raise serializers.ValidationError(
                "A team cannot play against itself."
            )

        # The organizing organization must own one of the teams.
        participating_organizations = {
            home_team.organization_id,
            away_team.organization_id,
        }

        if organizing_organization.pk not in participating_organizations:
            raise serializers.ValidationError({
                "organizing_organization":
                    "The organizing organization must own "
                    "either the home team or away team."
            })

        # Both teams must be registered in this competition season.
        for team in (home_team, away_team):
            registered = TeamCompetitionEntry.objects.filter(
                competition_season=competition_season,
                team=team,
                is_active=True,
            ).exists()

            if not registered:
                raise serializers.ValidationError(
                    f"{team.name} is not registered for "
                    f"{competition_season}."
                )

        # A selected venue must belong to one of the participating clubs.
        if venue and venue.organization_id not in participating_organizations:
            raise serializers.ValidationError({
                "venue":
                    "The selected venue must belong to one of "
                    "the participating organizations."
            })

        return attrs
