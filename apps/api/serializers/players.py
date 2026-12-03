#apps/api/serializers/players.py
from django.db import transaction
from rest_framework import serializers
from apps.football.models import Person, PlayerProfile, PlayerRegistration, PlayerPosition, Team, Season
from apps.organizations.models import Organization, Country
from apps.reference.models.position import Position


class PlayerSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(write_only=True)
    middle_name = serializers.CharField(required=False, allow_blank=True, write_only=True)
    last_name = serializers.CharField(write_only=True)

    #preferred_name = serializers.CharField(required=False, allow_blank=True, write_only=True)
    #gender = serializers.ChoiceField(choices=Person._meta.get_field("gender").choices, write_only=True)
    #date_of_birth = serializers.DateField(write_only=True)


    gender = serializers.ChoiceField(
    source="person.gender",
    choices=Person._meta.get_field("gender").choices
    )

    date_of_birth = serializers.DateField(source="person.date_of_birth")

    preferred_name = serializers.CharField(
        source="person.preferred_name",
        required=False,
        allow_blank=True
    )


    nationality = serializers.PrimaryKeyRelatedField(queryset=Country.objects.all(), write_only=True)
    photo = serializers.ImageField(required=False, allow_null=True, write_only=True)
    person_photo = serializers.ImageField(source="person.photo", read_only=True)
    full_name = serializers.CharField(source="person.full_name", read_only=True)
    nationality_name = serializers.CharField(source="person.nationality.name", read_only=True)




    organization = serializers.PrimaryKeyRelatedField(queryset=Organization.objects.all(), write_only=True)
    team = serializers.PrimaryKeyRelatedField(queryset=Team.objects.all(), write_only=True)
    season = serializers.PrimaryKeyRelatedField(queryset=Season.objects.all(), write_only=True)
    squad_number = serializers.IntegerField(required=False, allow_null=True, write_only=True)
    registration_type = serializers.ChoiceField(
        choices=PlayerRegistration._meta.get_field("registration_type").choices,
        required=False, write_only=True
    )
    start_date = serializers.DateField(write_only=True)
    position = serializers.PrimaryKeyRelatedField(queryset=Position.objects.all(), write_only=True)



    organization_name = serializers.SerializerMethodField()
    team_name = serializers.SerializerMethodField()
    season_name = serializers.SerializerMethodField()
    squad_number_display = serializers.SerializerMethodField()
    registration_type_display = serializers.SerializerMethodField()
    registration_start_date = serializers.SerializerMethodField()
    registration_end_date = serializers.SerializerMethodField()


    position_name = serializers.SerializerMethodField()



    class Meta:
        model = PlayerProfile
        fields = [
            "id",

            # Personal information
            "first_name",
            "middle_name",
            "last_name",
            "preferred_name",
            "full_name",
            "gender",
            "date_of_birth",
            "nationality",
            "nationality_name",
            "photo",
            "person_photo",

            # Football information
            "preferred_foot",
            "jersey_name",
            "current_height_cm",
            "current_weight_kg",

            # Registration input fields
            "organization",
            "team",
            "season",
            "squad_number",
            "registration_type",
            "start_date",

            # Registration display fields
            "organization_name",
            "team_name",
            "season_name",
            "squad_number_display",
            "registration_type_display",
            "registration_start_date",
            "registration_end_date",

            # Position
            "position",
            "position_name",
    ]

    #def get_team_name(self, obj):
       # registration = obj.registrations.filter(is_current=True).select_related("team").first()
        #return registration.team.name if registration else ""

    def get_position_name(self, obj):
        player_position = obj.positions.select_related("position").order_by("priority").first()
        return player_position.position.name if player_position else ""

    def current_registration(self, obj):
        return obj.registrations.filter(is_current=True).select_related(
            "organization", "team", "season"
        ).first()

    def get_organization_name(self, obj):
        r = self.current_registration(obj)
        return r.organization.name if r else ""

    def get_team_name(self, obj):
        r = self.current_registration(obj)
        return r.team.name if r else ""

    def get_season_name(self, obj):
        r = self.current_registration(obj)
        return r.season.name if r else ""

    def get_squad_number_display(self, obj):
        r = self.current_registration(obj)
        return r.squad_number if r else None

    def get_registration_type_display(self, obj):
        r = self.current_registration(obj)
        return r.get_registration_type_display() if r else ""

    def get_registration_start_date(self, obj):
        r = self.current_registration(obj)
        return r.start_date if r else None

    def get_registration_end_date(self, obj):
        r = self.current_registration(obj)
        return r.end_date if r else None

    def validate(self, attrs):
        request = self.context["request"]
        organization, team, season = attrs["organization"], attrs["team"], attrs["season"]
        if not request.user.memberships.filter(organization=organization, is_active=True, role__in=["OWNER", "ADMIN"]).exists():
            raise serializers.ValidationError("You cannot register players for this organization.")
        if team.organization_id != organization.id:
            raise serializers.ValidationError({"team": "This team does not belong to the selected organization."})
        if season.end_date < attrs["start_date"]:
            raise serializers.ValidationError({"start_date": "Registration cannot start after the season ends."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        organization = validated_data.pop("organization")
        team = validated_data.pop("team")
        season = validated_data.pop("season")
        position = validated_data.pop("position")

        squad_number = validated_data.pop("squad_number", None)

        registration_type = validated_data.pop(
            "registration_type",
            PlayerRegistration._meta.get_field("registration_type").default
        )

        start_date = validated_data.pop("start_date")

        # Extract nested Person fields (gender, date_of_birth, preferred_name)
        person_data = validated_data.pop("person", {})

        # Extract remaining Person fields
        person_fields = [
            "first_name",
            "middle_name",
            "last_name",
            "nationality",
            "photo",
        ]

        for field in person_fields:
            if field in validated_data:
                person_data[field] = validated_data.pop(field)

        person = Person.objects.create(**person_data)

        player = PlayerProfile.objects.create(
            person=person,
            **validated_data
        )

        PlayerRegistration.objects.create(
            player=player,
            organization=organization,
            team=team,
            season=season,
            squad_number=squad_number,
            registration_type=registration_type,
            start_date=start_date,
        )

        PlayerPosition.objects.create(
            player=player,
            position=position,
            priority=1
        )

        return player
