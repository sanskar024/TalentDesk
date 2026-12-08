from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import CandidateViewSet, JobViewSet, approve_action, chat, documents, import_candidates, login_view, logout_view, metrics, reject_action, session_info
router = DefaultRouter()
router.register("candidates", CandidateViewSet)
router.register("jobs", JobViewSet)
urlpatterns = [path("", include(router.urls)), path("metrics/", metrics), path("import/candidates/", import_candidates), path("documents/", documents), path("chat/", chat), path("session/", session_info), path("login/", login_view), path("logout/", logout_view), path("actions/<int:action_id>/approve/", approve_action), path("actions/<int:action_id>/reject/", reject_action)]
