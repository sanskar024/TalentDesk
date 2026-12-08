from django.db import models

class Job(models.Model):
    title = models.CharField(max_length=140)
    department = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, default="Open", choices=[("Open", "Open"), ("Paused", "Paused"), ("Closed", "Closed")])
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title

class Candidate(models.Model):
    STAGES = [(x, x) for x in ["Applied", "Screening", "Interview", "Offer", "Hired", "Rejected"]]
    name = models.CharField(max_length=140)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=140, blank=True)
    location = models.CharField(max_length=120, blank=True)
    stage = models.CharField(max_length=20, choices=STAGES, default="Applied")
    source = models.CharField(max_length=80, blank=True)
    notice_period_days = models.PositiveSmallIntegerField(null=True, blank=True)
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.SET_NULL, related_name="candidates")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta: ordering = ["-updated_at"]
    def __str__(self): return self.name

class PolicyDocument(models.Model):
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to="policies/")
    extracted_text = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class ProposedAction(models.Model):
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="proposals")
    from_stage = models.CharField(max_length=20)
    to_stage = models.CharField(max_length=20)
    requested_by = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="requested_actions")
    approved_by = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_actions")
    status = models.CharField(max_length=20, default="Pending", choices=[("Pending", "Pending"), ("Approved", "Approved"), ("Rejected", "Rejected")])
    created_at = models.DateTimeField(auto_now_add=True)
    executed_at = models.DateTimeField(null=True, blank=True)
