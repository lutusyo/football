from django.contrib import admin
from apps.matches.models.match_proposal_history import MatchProposalHistory


@admin.register(MatchProposalHistory)
class MatchProposalHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "match",
        "action",
        "organization",
        "performed_by",
        "created_at",
    )

    list_filter = (
        "action",
        "organization",
    )

    search_fields = (
        "match__home_team__name",
        "match__away_team__name",
        "organization__name",
        "performed_by__email",
    )

    readonly_fields = (
        "match",
        "action",
        "performed_by",
        "organization",
        "proposed_kickoff",
        "proposed_venue",
        "message",
        "created_at",
        "updated_at",
    )