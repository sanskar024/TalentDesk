from django.contrib import admin
from .models import Candidate, Job, PolicyDocument, ProposedAction
admin.site.register([Candidate, Job, PolicyDocument, ProposedAction])
