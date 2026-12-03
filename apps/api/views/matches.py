# apps/api/views/matches.py

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from rest_framework import mixins, serializers, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.matches.models import Match, MatchProposalHistory
from apps.football.models.venue import Venue

from ..serializers.matches import MatchSerializer


class CounterProposalSerializer(serializers.Serializer):
    kickoff = serializers.DateTimeField(required=False)
    venue = serializers.PrimaryKeyRelatedField(
        queryset=Venue.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    message = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if "kickoff" not in attrs and "venue" not in attrs:
            raise serializers.ValidationError(
                "Provide a proposed kickoff or venue."
            )
        return attrs


class MatchViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    GenericViewSet,
):
    serializer_class = MatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.is_superuser:
            return Match.objects.select_related(
                "organizing_organization",
                "competition_season__competition",
                "competition_season__season",
                "home_team__organization",
                "away_team__organization",
                "venue",
                "proposed_by",
                "last_responded_by",
            ).all()

        organization_ids = user.memberships.filter(
            is_active=True,
        ).values_list("organization_id", flat=True)

        return Match.objects.filter(
            Q(home_team__organization_id__in=organization_ids)
            | Q(away_team__organization_id__in=organization_ids)
        ).select_related(
            "organizing_organization",
            "competition_season__competition",
            "competition_season__season",
            "home_team__organization",
            "away_team__organization",
            "venue",
            "proposed_by",
            "last_responded_by",
        ).distinct()

    def _is_manager(self, organization):
        user = self.request.user

        if user.is_superuser:
            return True

        return user.memberships.filter(
            organization=organization,
            is_active=True,
            role__in=["OWNER", "ADMIN"],
        ).exists()

    def _require_manager(self, organization):
        if not self._is_manager(organization):
            raise PermissionDenied(
                "You are not authorized to manage matches for this organization."
            )

    def _receiving_organization(self, match):
        """
        Return the organization opposite to the organizing organization.
        """
        if not match.organizing_organization_id:
            raise ValidationError(
                "This match has no organizing organization assigned."
            )

        if match.home_team.organization_id == match.organizing_organization_id:
            return match.away_team.organization

        if match.away_team.organization_id == match.organizing_organization_id:
            return match.home_team.organization

        raise ValidationError(
            "The organizing organization must own one of the participating teams."
        )

    def _record_history(
        self,
        match,
        action,
        organization,
        message="",
        proposed_kickoff=None,
        proposed_venue=None,
    ):
        return MatchProposalHistory.objects.create(
            match=match,
            action=action,
            performed_by=self.request.user,
            organization=organization,
            message=message,
            proposed_kickoff=proposed_kickoff,
            proposed_venue=proposed_venue,
        )

    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user
        organization = serializer.validated_data["organizing_organization"]

        self._require_manager(organization)

        home_team = serializer.validated_data["home_team"]
        away_team = serializer.validated_data["away_team"]

        if organization.pk not in {
            home_team.organization_id,
            away_team.organization_id,
        }:
            raise ValidationError({
                "organizing_organization":
                    "The organizing organization must own one of the participating teams."
            })

        is_internal = (
            home_team.organization_id == away_team.organization_id
        )

        agreement_status = "ACCEPTED" if is_internal else "PROPOSED"

        match = serializer.save(
            agreement_status=agreement_status,
            proposed_by=user,
        )

        self._record_history(
            match=match,
            action=MatchProposalHistory.ActionChoices.PROPOSED,
            organization=organization,
            proposed_kickoff=match.kickoff,
            proposed_venue=match.venue,
            message="Match created.",
        )

        if is_internal:
            self._record_history(
                match=match,
                action=MatchProposalHistory.ActionChoices.ACCEPTED,
                organization=organization,
                proposed_kickoff=match.kickoff,
                proposed_venue=match.venue,
                message="Internal match automatically confirmed.",
            )

    def _get_match(self):
        return self.get_object()

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def accept(self, request, pk=None):
        match = self._get_match()

        if match.agreement_status not in ["PROPOSED", "COUNTER_PROPOSED"]:
            raise ValidationError("This proposal is no longer awaiting acceptance.")

        if match.agreement_status == "PROPOSED":
            responding_organization = self._receiving_organization(match)
        else:
            # The original organizer must accept the counterproposal.
            responding_organization = match.organizing_organization

        self._require_manager(responding_organization)

        if match.agreement_status == "COUNTER_PROPOSED":
            counterproposal = match.proposal_history.filter(
                action=MatchProposalHistory.ActionChoices.COUNTER_PROPOSED
            ).order_by("-created_at").first()

            if not counterproposal:
                raise ValidationError("Counterproposal history was not found.")

            match.kickoff = counterproposal.proposed_kickoff
            match.venue = counterproposal.proposed_venue

        match.agreement_status = "ACCEPTED"
        match.last_responded_by = request.user
        match.last_responded_at = timezone.now()

        match.save(
            update_fields=[
                "kickoff",
                "venue",
                "agreement_status",
                "last_responded_by",
                "last_responded_at",
                "updated_at",
            ]
        )

        self._record_history(
            match=match,
            action=MatchProposalHistory.ActionChoices.ACCEPTED,
            organization=responding_organization,
            proposed_kickoff=match.kickoff,
            proposed_venue=match.venue,
            message="Match proposal accepted.",
        )

        return Response(self.get_serializer(match).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def decline(self, request, pk=None):
        match = self._get_match()

        if match.agreement_status not in ["PROPOSED", "COUNTER_PROPOSED"]:
            raise ValidationError("This proposal cannot be declined.")

        if match.agreement_status == "PROPOSED":
            responding_organization = self._receiving_organization(match)
        else:
            responding_organization = match.organizing_organization

        self._require_manager(responding_organization)

        message = request.data.get("message", "")

        match.agreement_status = "DECLINED"
        match.last_responded_by = request.user
        match.last_responded_at = timezone.now()
        match.save(
            update_fields=[
                "agreement_status",
                "last_responded_by",
                "last_responded_at",
                "updated_at",
            ]
        )

        self._record_history(
            match=match,
            action=MatchProposalHistory.ActionChoices.DECLINED,
            organization=responding_organization,
            message=message,
        )

        return Response(self.get_serializer(match).data)

    @action(detail=True, methods=["post"], url_path="counter-propose")
    @transaction.atomic
    def counter_propose(self, request, pk=None):
        match = self._get_match()

        if match.agreement_status != "PROPOSED":
            raise ValidationError(
                "Only a pending proposal can receive a counterproposal."
            )

        responding_organization = self._receiving_organization(match)
        self._require_manager(responding_organization)

        counter_serializer = CounterProposalSerializer(data=request.data)
        counter_serializer.is_valid(raise_exception=True)

        data = counter_serializer.validated_data

        proposed_kickoff = data.get("kickoff", match.kickoff)
        proposed_venue = data.get("venue", match.venue)

        participating_organizations = {
            match.home_team.organization_id,
            match.away_team.organization_id,
        }

        if (
            proposed_venue
            and proposed_venue.organization_id not in participating_organizations
        ):
            raise ValidationError({
                "venue":
                    "The proposed venue must belong to one of the participating organizations."
            })

        match.agreement_status = "COUNTER_PROPOSED"
        match.last_responded_by = request.user
        match.last_responded_at = timezone.now()

        match.save(
            update_fields=[
                "agreement_status",
                "last_responded_by",
                "last_responded_at",
                "updated_at",
            ]
        )

        self._record_history(
            match=match,
            action=MatchProposalHistory.ActionChoices.COUNTER_PROPOSED,
            organization=responding_organization,
            proposed_kickoff=proposed_kickoff,
            proposed_venue=proposed_venue,
            message=data.get("message", ""),
        )

        return Response(self.get_serializer(match).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def withdraw(self, request, pk=None):
        match = self._get_match()

        if match.agreement_status not in ["PROPOSED", "COUNTER_PROPOSED"]:
            raise ValidationError("Only a pending proposal can be withdrawn.")

        organization = match.organizing_organization
        self._require_manager(organization)

        match.agreement_status = "WITHDRAWN"
        match.last_responded_by = request.user
        match.last_responded_at = timezone.now()

        match.save(
            update_fields=[
                "agreement_status",
                "last_responded_by",
                "last_responded_at",
                "updated_at",
            ]
        )

        self._record_history(
            match=match,
            action=MatchProposalHistory.ActionChoices.WITHDRAWN,
            organization=organization,
            message=request.data.get("message", ""),
        )

        return Response(self.get_serializer(match).data)
