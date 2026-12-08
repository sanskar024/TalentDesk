import csv
import io
import re

from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Count, Q
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .assistant import answer_question
from .models import Candidate, Job, PolicyDocument, ProposedAction
from .permissions import IsRecruiter
from .serializers import CandidateSerializer, JobSerializer, PolicyDocumentSerializer


MAX_UPLOAD_BYTES = 5 * 1024 * 1024

class JobViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsRecruiter()]
    queryset = Job.objects.annotate(candidate_count=Count("candidates")).order_by("-created_at")
    serializer_class = JobSerializer

class CandidateViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsRecruiter()]
    queryset = Candidate.objects.select_related("job").all()
    serializer_class = CandidateSerializer
    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get("search")
        stage = self.request.query_params.get("stage")
        if search: qs = qs.filter(Q(name__icontains=search) | Q(email__icontains=search) | Q(role__icontains=search))
        if stage and stage != "All": qs = qs.filter(stage=stage)
        return qs

@api_view(["GET"])
def session_info(request):
    get_token(request)
    return Response({"authenticated": request.user.is_authenticated, "is_staff": request.user.is_authenticated and request.user.is_staff, "username": request.user.username if request.user.is_authenticated else ""})

@api_view(["POST"])
def login_view(request):
    username = request.data.get("username", "")
    user = authenticate(request, username=username, password=request.data.get("password", ""))
    if user is None: return Response({"error": "Username or password is incorrect."}, status=400)
    login(request, user)
    return Response({"authenticated": True, "is_staff": user.is_staff, "username": user.username})

@api_view(["POST"])
def logout_view(request):
    logout(request)
    return Response({"authenticated": False})

@api_view(["GET"])
def metrics(request):
    return Response({"candidates": Candidate.objects.count(), "open_jobs": Job.objects.filter(status="Open").count(),
                      "interviews": Candidate.objects.filter(stage="Interview").count(), "offers": Candidate.objects.filter(stage="Offer").count(),
                      "recent": CandidateSerializer(Candidate.objects.select_related("job").order_by("-created_at")[:5], many=True).data,
                      "stage_counts": {stage: Candidate.objects.filter(stage=stage).count() for stage, _ in Candidate.STAGES}})

@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def import_candidates(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return Response({"error": "Sign in with a staff account to import candidates."}, status=403)
    uploaded = request.FILES.get("file")
    if not uploaded or not uploaded.name.lower().endswith(".csv"):
        return Response({"error": "Upload a CSV file."}, status=400)
    if uploaded.size > MAX_UPLOAD_BYTES:
        return Response({"error": "Upload a CSV no larger than 5 MB."}, status=400)
    try:
        raw = uploaded.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw))
        if not reader.fieldnames: raise ValueError("CSV has no header row.")
    except Exception as exc: return Response({"error": str(exc)}, status=400)
    aliases = {"name": ["name", "candidate", "full name", "candidate name"], "email": ["email", "email address", "e-mail"], "role": ["role", "position", "job", "job title"], "location": ["location", "city"], "stage": ["stage", "status", "pipeline stage"], "source": ["source", "channel"], "notice_period_days": ["notice period", "notice period days", "notice_days"]}
    mapping = {}
    for canonical, opts in aliases.items():
        for head in reader.fieldnames:
            normalized = re.sub(r"[^a-z0-9 ]", "", head.lower()).strip()
            if normalized in opts: mapping[canonical] = head; break
    if "email" not in mapping: return Response({"error": "Could not find an email column. Supported headers include Email, E-mail, and Email Address."}, status=400)
    if "name" not in mapping:
        return Response({"error": "Could not find a name column. Use a header such as Name or Full Name."}, status=400)
    created = updated = skipped = 0
    allowed_stages = {s for s, _ in Candidate.STAGES}
    for row in reader:
        clean = {key: str(row.get(col, "") or "").strip() for key, col in mapping.items()}
        email = re.sub(r"\s+", "", clean.get("email", "")).lower()
        name = re.sub(r"\s+", " ", clean.get("name", "")).strip(" ,;-")
        try:
            validate_email(email)
        except ValidationError:
            skipped += 1
            continue
        if not name or len(name) > 140 or len(email) > 254:
            skipped += 1
            continue
        stage = clean.get("stage", "Applied").strip().title()
        if stage not in allowed_stages: stage = "Applied"
        defaults = {"name": name, "email": email}
        for field, max_length in (("role", 140), ("location", 120), ("source", 80)):
            if field in clean:
                defaults[field] = clean[field][:max_length]
        if "stage" in clean:
            defaults["stage"] = stage
        if "notice_period_days" in clean:
            value = clean["notice_period_days"].casefold()
            notice = re.fullmatch(r"(\d{1,5})(?:\s+days?)?", value)
            days = int(notice.group(1)) if notice else None
            if value in {"immediate", "immediately"}:
                days = 0
            defaults["notice_period_days"] = days if days is not None and days <= 32767 else None
        try:
            _, was_created = Candidate.objects.update_or_create(email__iexact=email, defaults=defaults)
        except Candidate.MultipleObjectsReturned:
            skipped += 1
            continue
        created += int(was_created); updated += int(not was_created)
    return Response({"created": created, "updated": updated, "skipped": skipped, "columns": mapping})

@api_view(["GET", "POST"])
@parser_classes([MultiPartParser, FormParser])
def documents(request):
    if request.method == "GET": return Response(PolicyDocumentSerializer(PolicyDocument.objects.order_by("-uploaded_at"), many=True).data)
    if not request.user.is_authenticated or not request.user.is_staff:
        return Response({"error": "Sign in with a staff account to upload policy documents."}, status=403)
    f = request.FILES.get("file")
    if not f or not (f.name.lower().endswith(".txt") or f.name.lower().endswith(".pdf")):
        return Response({"error": "Upload a .txt or .pdf policy document."}, status=400)
    if f.size > MAX_UPLOAD_BYTES:
        return Response({"error": "Upload a policy no larger than 5 MB."}, status=400)
    try:
        if f.name.lower().endswith(".pdf"):
            from pypdf import PdfReader
            text = "\n".join(page.extract_text() or "" for page in PdfReader(f).pages)
        else: text = f.read().decode("utf-8-sig")
    except Exception as exc: return Response({"error": f"Could not read this document: {exc}"}, status=400)
    if not text.strip():
        return Response({"error": "This document has no readable text."}, status=400)
    obj = PolicyDocument.objects.create(name=f.name, file=f, extracted_text=text[:100000])
    return Response(PolicyDocumentSerializer(obj).data, status=201)

def make_proposal(question, user):
    match = re.search(
        r"^(?:please\s+)?(?:move|change|update|set)\s+(?:candidate\s+)?(.+?)"
        r"\s+(?:to|into)\s+(Applied|Screening|Interview|Offer|Hired|Rejected)[.!?\s]*$",
        question,
        re.I,
    )
    if not match:
        return None
    if not user.is_authenticated or not user.is_staff:
        return {"error": "Sign in with a staff account to propose a stage change."}

    name, stage = match.group(1).strip(" \"'"), match.group(2).title()
    matches = list(Candidate.objects.filter(name__iexact=name)[:2])
    if not matches and name:
        matches = list(Candidate.objects.filter(name__icontains=name)[:2])
    if not matches:
        return {"error": f"I couldn't find a candidate matching '{name}'."}
    if len(matches) > 1:
        return {"error": "More than one candidate matches that name. Use a unique full name."}
    candidate = matches[0]
    if candidate.stage == stage:
        return {"error": f"{candidate.name} is already in {stage}."}
    proposal = ProposedAction.objects.create(
        candidate=candidate, from_stage=candidate.stage, to_stage=stage, requested_by=user
    )
    return {
        "id": proposal.id,
        "candidate": candidate.name,
        "from_stage": proposal.from_stage,
        "to_stage": stage,
        "status": proposal.status,
    }


@api_view(["POST"])
def chat(request):
    question = str(request.data.get("message", "")).strip()
    if not question:
        return Response({"error": "Type a question first."}, status=400)
    proposal = make_proposal(question, request.user)
    if proposal:
        if "error" in proposal:
            return Response({"answer": proposal["error"], "sources": [], "proposal": None})
        return Response({
            "answer": f"Approve the proposed move for {proposal['candidate']} to update their stage.",
            "sources": [{"label": "Candidate records", "detail": "Current candidate stage"}],
            "proposal": proposal,
        })
    answer, sources, mode = answer_question(question)
    return Response({"answer": answer, "sources": sources, "proposal": None, "mode": mode})


@api_view(["POST"])
@permission_classes([IsRecruiter])
@transaction.atomic
def approve_action(request, action_id):
    actions = ProposedAction.objects.filter(pk=action_id, requested_by=request.user)
    now = timezone.now()
    claimed = actions.filter(status="Pending").update(
        status="Approved", approved_by=request.user, executed_at=now,
    )
    if not claimed:
        if actions.exists():
            return Response({"error": "This proposal has already been resolved."}, status=409)
        return Response({"error": "Proposal not found."}, status=404)
    proposal = actions.select_related("candidate").get()
    updated = Candidate.objects.filter(pk=proposal.candidate_id, stage=proposal.from_stage).update(
        stage=proposal.to_stage, updated_at=now,
    )
    if not updated:
        transaction.set_rollback(True)
        return Response({"error": "Candidate stage changed since this proposal. Ask the assistant to create a fresh proposal."}, status=409)
    return Response({"status": "Approved", "candidate": proposal.candidate.name, "stage": proposal.to_stage})


@api_view(["POST"])
@permission_classes([IsRecruiter])
def reject_action(request, action_id):
    actions = ProposedAction.objects.filter(pk=action_id, requested_by=request.user)
    if actions.filter(status="Pending").update(status="Rejected", approved_by=request.user):
        return Response({"status": "Rejected"})
    if actions.exists():
        return Response({"error": "This proposal has already been resolved."}, status=409)
    return Response({"error": "Proposal not found."}, status=404)
