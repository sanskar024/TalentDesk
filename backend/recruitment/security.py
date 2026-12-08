from secrets import token_urlsafe

from django.core.signing import BadSignature, Signer
from rest_framework.authentication import SessionAuthentication


class WorkspaceCsrf(SessionAuthentication):
    def authenticate(self, request):
        # DRF's default session authenticator applies this check only after login.
        self.enforce_csrf(request)
        return None


def proposal_signer(key):
    return Signer(key=key, salt="talentdesk.proposal", fallback_keys=[])


def issue_proposal_token(session, action_id):
    key = session.get("talentdesk_proposal_key")
    if not key:
        key = token_urlsafe(32)
        session["talentdesk_proposal_key"] = key
    return proposal_signer(key).sign(str(action_id))


def can_resolve_proposal(request, action_id):
    token = request.data.get("confirmation_token")
    key = request.session.get("talentdesk_proposal_key")
    if not isinstance(token, str) or not key:
        return False
    try:
        return proposal_signer(key).unsign(token) == str(action_id)
    except BadSignature:
        return False
