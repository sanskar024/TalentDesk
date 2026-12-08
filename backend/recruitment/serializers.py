from rest_framework import serializers
from .models import Candidate, Job, PolicyDocument

class JobSerializer(serializers.ModelSerializer):
    candidate_count = serializers.IntegerField(read_only=True)
    class Meta: model = Job; fields = "__all__"

class CandidateSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True, default="")
    class Meta: model = Candidate; fields = "__all__"

class PolicyDocumentSerializer(serializers.ModelSerializer):
    class Meta: model = PolicyDocument; fields = ["id", "name", "uploaded_at"]
