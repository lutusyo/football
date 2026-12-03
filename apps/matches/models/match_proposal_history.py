
from django.conf import settings
from django.db import models

from apps.core.base_models import BaseModel
from apps.organizations.models import Organization
from apps.football.models.venue import Venue
from .match import Match


class MatchProposalHistory(BaseModel):
    """
    Permanent record of actions taken during a match proposal workflow.
    """

    class ActionChoices(models.TextChoices):
        PROPOSED = "PROPOSED", "Proposed"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        COUNTER_PROPOSED = "COUNTER_PROPOSED", "Counter Proposed"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name="proposal_history",
    )

    action = models.CharField(
        max_length=25,
        choices=ActionChoices.choices,
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="match_proposal_actions",
    )

    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="match_proposal_actions",
    )

    # Snapshot of the proposed match details at the time of this action.
    proposed_kickoff = models.DateTimeField(
        null=True,
        blank=True,
    )

    proposed_venue = models.ForeignKey(
        Venue,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="match_proposal_history",
    )

    message = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]

        verbose_name = "Match Proposal History"
        verbose_name_plural = "Match Proposal History"

    def __str__(self):
        return (
            f"{self.match} - {self.get_action_display()} "
            f"by {self.organization}"
        )
