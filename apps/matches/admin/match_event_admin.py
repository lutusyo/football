# apps/matches/admin/match_event_admin.py

from django.contrib import admin
from apps.matches.models.match_event import MatchEvent


admin.site.register(MatchEvent)
