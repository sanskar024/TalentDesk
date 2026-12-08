import csv, io, json, os, re, urllib.request
from datetime import datetime
from django.contrib.auth import authenticate, login, logout
from django.db.models import Count, Q
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Candidate, Job, PolicyDocument, ProposedAction
from .permissions import IsRecruiter
from .serializers import CandidateSerializer, JobSerializer, PolicyDocumentSerializer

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
    created = updated = skipped = 0
    allowed_stages = {s for s, _ in Candidate.STAGES}
    for row in reader:
        clean = {key: str(row.get(col, "") or "").strip() for key, col in mapping.items()}
        email = re.sub(r"\s+", "", clean.get("email", "")).lower()
        name = re.sub(r"\s+", " ", clean.get("name", "")).strip(" ,;-")
        if not email or "@" not in email or not name: skipped += 1; continue
        stage = clean.get("stage", "Applied").strip().title()
        if stage not in allowed_stages: stage = "Applied"
        notice = re.search(r"\d+", clean.get("notice_period_days", ""))
        defaults = {"name": name, "role": clean.get("role", ""), "location": clean.get("location", ""), "stage": stage, "source": clean.get("source", ""), "notice_period_days": int(notice.group()) if notice else None}
        obj, was_created = Candidate.objects.update_or_create(email=email, defaults=defaults)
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
    try:
        if f.name.lower().endswith(".pdf"):
            from pypdf import PdfReader
            text = "\n".join(page.extract_text() or "" for page in PdfReader(f).pages)
        else: text = f.read().decode("utf-8")
    except Exception as exc: return Response({"error": f"Could not read this document: {exc}"}, status=400)
    obj = PolicyDocument.objects.create(name=f.name, file=f, extracted_text=text[:100000])
    return Response(PolicyDocumentSerializer(obj).data, status=201)

def find_policy(query):
    terms = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", query) if len(w) > 2]
    hits = []
    for doc in PolicyDocument.objects.all():
        paragraphs = [p.strip() for p in re.split(r"\n+|(?<=[.!?])\s+", doc.extracted_text) if p.strip()]
        ranked = sorted(((sum(t in p.lower() for t in terms), p) for p in paragraphs), reverse=True)
        for score, p in ranked[:3]:
            if score: hits.append((score, p[:600], f"{doc.name}"))
    return sorted(hits, reverse=True)[:5]

def answer_with_groq(question, context):
    key = os.getenv("GROQ_API_KEY")
    if not key: return None
    payload = {"model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"), "temperature": 0.1,
               "messages": [{"role": "system", "content": "You are a recruiting assistant. Answer only from supplied source context. Do not infer missing details. If the context does not support an answer, say you don't know. Cite sources inline as [Source: ...]. Never perform or claim to perform changes."},
                            {"role": "user", "content": f"Question: {question}\n\nSource context:\n{context}"}]}
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as response: return json.loads(response.read())["choices"][0]["message"]["content"]
    except Exception: return None

def make_proposal(question, user):
    match = re.search(r"(?:move|change|update|set)\s+(?:candidate\s+)?(.+?)\s+(?:to|into)\s+(Applied|Screening|Interview|Offer|Hired|Rejected)\b", question, re.I)
    if not match: return None
    name, stage = match.group(1).strip(" \"'"), match.group(2).title()
    candidate = Candidate.objects.filter(name__icontains=name).first()
    if not candidate: return {"error": f"I couldn't find a candidate matching '{name}'."}
    if candidate.stage == stage: return {"error": f"{candidate.name} is already in {stage}."}
    proposal = ProposedAction.objects.create(candidate=candidate, from_stage=candidate.stage, to_stage=stage, requested_by=user if user.is_authenticated else None)
    return {"proposal": {"id": proposal.id, "candidate": candidate.name, "from_stage": proposal.from_stage, "to_stage": stage, "status": proposal.status}}

@api_view(["POST"])
def chat(request):
    question = str(request.data.get("message", "")).strip()
    if not question: return Response({"error": "Type a question first."}, status=400)
    proposal = make_proposal(question, request.user)
    if proposal and "error" in proposal: return Response({"answer": proposal["error"], "sources": [], "proposal": None})
    candidates = Candidate.objects.select_related("job").all()
    jobs = Job.objects.all()
    sources, context = [], []
    if re.search(r"join|available|soon|notice", question, re.I):
        soon = candidates.filter(notice_period_days__lte=30).order_by("notice_period_days")
        rows = [f"{c.name} — {c.role or c.job.title if c.job else c.role or 'role not specified'}; {c.notice_period_days} days notice; stage {c.stage}" for c in soon]
        context.append("Candidates with notice period of 30 days or less: " + ("; ".join(rows) if rows else "none recorded"))
        sources.append({"label": "Candidate records", "detail": f"{soon.count()} candidates with notice period ≤30 days"})
    if re.search(r"candidate|applicant|stage|pipeline|interview|offer|hired|screening|rejected|move|change|update", question, re.I):
        data = list(candidates.order_by("name")[:100])
        context.append("Candidate records: " + "; ".join(f"{c.name} ({c.email}), role {c.role or 'unspecified'}, stage {c.stage}, notice period {c.notice_period_days if c.notice_period_days is not None else 'unknown'} days" for c in data))
        sources.append({"label": "Candidate records", "detail": f"{len(data)} candidate records"})
    if re.search(r"job|role|opening|position|vacanc", question, re.I):
        rows = [f"{j.title} ({j.department or 'no department'}, {j.location or 'location not set'}), status {j.status}" for j in jobs]
        context.append("Job records: " + ("; ".join(rows) if rows else "No jobs recorded"))
        sources.append({"label": "Job records", "detail": f"{jobs.count()} jobs"})
    policy_hits = find_policy(question)
    for _, text, source in policy_hits:
        context.append(f"Policy excerpt from {source}: {text}")
        if not any(s["label"] == source for s in sources): sources.append({"label": source, "detail": "Uploaded policy document"})
    if not context: context = ["No relevant candidate, job, or policy context was found."]
    prompt_context = "\n".join(context)
    answer = answer_with_groq(question, prompt_context)
    if not answer:
        if "Candidates with notice period" in prompt_context:
            soon = candidates.filter(notice_period_days__lte=30).order_by("notice_period_days")
            answer = "Candidates recorded as available within 30 days: " + (", ".join(f"{c.name} ({c.notice_period_days} days)" for c in soon) if soon else "I don't know—no matching notice periods are recorded.")
        elif policy_hits: answer = "Relevant policy text: " + " ".join(x[1] for x in policy_hits[:3])
        elif "Candidate records:" in prompt_context: answer = f"There are {candidates.count()} candidates in the system. Ask about a specific candidate or stage for details."
        elif "Job records:" in prompt_context: answer = f"There are {jobs.count()} jobs in the system. " + ("; ".join(f"{j.title}: {j.status}" for j in jobs[:8]) if jobs.exists() else "No jobs have been added yet.")
        else: answer = "I don't know based on the current candidate, job, and uploaded policy data."
    return Response({"answer": answer, "sources": sources, "proposal": proposal.get("proposal") if proposal else None, "mode": "groq" if os.getenv("GROQ_API_KEY") else "grounded-fallback"})

@api_view(["POST"])
@permission_classes([IsRecruiter])
def approve_action(request, action_id):
    try: proposal = ProposedAction.objects.select_related("candidate").get(pk=action_id)
    except ProposedAction.DoesNotExist: return Response({"error": "Proposal not found."}, status=404)
    if proposal.status != "Pending": return Response({"error": "This proposal has already been resolved."}, status=409)
    if proposal.candidate.stage != proposal.from_stage: return Response({"error": "Candidate stage changed since this proposal. Ask the assistant to create a fresh proposal."}, status=409)
    proposal.candidate.stage = proposal.to_stage
    proposal.candidate.save(update_fields=["stage", "updated_at"])
    proposal.status = "Approved"; proposal.approved_by = request.user; proposal.executed_at = timezone.now()
    proposal.save(update_fields=["status", "approved_by", "executed_at"])
    return Response({"status": "Approved", "candidate": proposal.candidate.name, "stage": proposal.to_stage})

@api_view(["POST"])
@permission_classes([IsRecruiter])
def reject_action(request, action_id):
    try: proposal = ProposedAction.objects.get(pk=action_id, status="Pending")
    except ProposedAction.DoesNotExist: return Response({"error": "Pending proposal not found."}, status=404)
    proposal.status = "Rejected"; proposal.approved_by = request.user; proposal.save(update_fields=["status", "approved_by"])
    return Response({"status": "Rejected"})
