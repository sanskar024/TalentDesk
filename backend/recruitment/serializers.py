from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import Candidate, Job, PolicyDocument

class JobSerializer(serializers.ModelSerializer):
    candidate_count = serializers.IntegerField(read_only=True)
    class Meta: model = Job; fields = "__all__"

class CandidateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=254, validators=[UniqueValidator(queryset=Candidate.objects.all(), lookup="iexact")])
    job_title = serializers.CharField(source="job.title", read_only=True, default="")
    class Meta: model = Candidate; fields = "__all__"

    def validate_email(self, value):
        return value.lower()

class PolicyDocumentSerializer(serializers.ModelSerializer):
    class Meta: model = PolicyDocument; fields = ["id", "name", "uploaded_at"]
