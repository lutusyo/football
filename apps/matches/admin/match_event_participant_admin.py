# match_event_particippant_admin.py

from django.contrib import admin
from apps.matches.models.match_event_participant import MatchEventParticipant


admin.site.register(MatchEventParticipant)
