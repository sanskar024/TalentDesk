from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import CandidateViewSet, JobViewSet, approve_action, chat, documents, import_candidates, metrics, reject_action
router = DefaultRouter()
router.register("candidates", CandidateViewSet)
router.register("jobs", JobViewSet)
urlpatterns = [
    path("", include(router.urls)),
    path("metrics/", metrics),
    path("import/candidates/", import_candidates),
    path("documents/", documents),
    path("chat/", chat),
    path("actions/<int:action_id>/approve/", approve_action),
    path("actions/<int:action_id>/reject/", reject_action),
]
