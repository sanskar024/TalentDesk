import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from rest_framework.test import APIClient, APITestCase

from .models import Candidate, Job, ProposedAction


class WorkspaceTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user('recruiter', password='test-only', is_staff=True)
        cls.other_staff = get_user_model().objects.create_user('other', is_staff=True)
        cls.viewer = get_user_model().objects.create_user('viewer')
        cls.job = Job.objects.create(title='Backend Engineer')
        cls.candidate = Candidate.objects.create(
            name='Alex Chen', email='alex@example.com', stage='Interview', notice_period_days=0, job=cls.job,
        )

    def setUp(self):
        settings = patch.dict(os.environ, {'GROQ_API_KEY': ''})
        settings.start()
        self.addCleanup(settings.stop)

    def ask(self, question):
        response = self.client.post('/api/chat/', {'message': question}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def upload(self, endpoint, name, content):
        return self.client.post(endpoint, {'file': SimpleUploadedFile(name, content)}, format='multipart')

    def act(self, proposal, action):
        return self.client.post(f'/api/actions/{proposal["id"]}/{action}/', {}, format='json')

    def assert_stage(self, stage):
        self.candidate.refresh_from_db()
        self.assertEqual(self.candidate.stage, stage)

    def test_login_and_logout_with_session_and_csrf(self):
        browser = APIClient(enforce_csrf_checks=True)
        self.assertFalse(browser.get('/api/session/').data['authenticated'])
        login = browser.post('/api/login/', {'username': 'recruiter', 'password': 'test-only'}, format='json', HTTP_X_CSRFTOKEN=browser.cookies['csrftoken'].value)
        self.assertTrue(login.data['is_staff'])
        self.assertEqual(browser.get('/api/session/').data['username'], 'recruiter')
        logout = browser.post('/api/logout/', {}, format='json', HTTP_ORIGIN='http://127.0.0.1:5173', HTTP_X_CSRFTOKEN=browser.cookies['csrftoken'].value)
        self.assertFalse(logout.data['authenticated'])

    def test_candidate_and_job_crud(self):
        self.client.force_authenticate(self.staff)
        job = self.client.post('/api/jobs/', {'title': 'QA engineer'}, format='json')
        self.assertEqual(job.status_code, 201)
        job_url = f'/api/jobs/{job.data["id"]}/'
        self.assertEqual(self.client.get(job_url).data['title'], 'QA engineer')
        self.assertEqual(self.client.patch(job_url, {'status': 'Paused'}, format='json').data['status'], 'Paused')

        candidate = self.client.post('/api/candidates/', {
            'name': 'New Candidate', 'email': 'NEW@example.com', 'job': job.data['id'], 'notice_period_days': 0,
        }, format='json')
        self.assertEqual(candidate.status_code, 201)
        self.assertEqual(candidate.data['email'], 'new@example.com')
        candidate_url = f'/api/candidates/{candidate.data["id"]}/'
        update = self.client.patch(candidate_url, {'stage': 'Screening'}, format='json')
        self.assertEqual(update.data['stage'], 'Screening')
        self.assertEqual(update.data['notice_period_days'], 0)
        filtered = self.client.get('/api/candidates/', {'search': 'New', 'stage': 'Screening'})
        self.assertEqual([row['name'] for row in filtered.data], ['New Candidate'])
        self.assertEqual(self.client.delete(job_url).status_code, 204)
        self.assertIsNone(self.client.get(candidate_url).data['job'])
        self.assertEqual(self.client.delete(candidate_url).status_code, 204)

    def test_messy_csv_normalizes_and_updates_by_email(self):
        self.client.force_authenticate(self.staff)
        # Seed the duplicate deliberately so no second row is created for the same email.
        Candidate.objects.create(name='Kabir Singh', email='KABIR.SINGH@example.com')
        sample = Path(__file__).resolve().parents[2] / 'sample-data' / 'messy_candidates.csv'
        response = self.upload('/api/import/candidates/', sample.name, sample.read_bytes())
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data['created'], response.data['updated'], response.data['skipped']), (4, 1, 1))
        self.assertEqual(Candidate.objects.filter(email__iexact='kabir.singh@example.com').count(), 1)
        self.assertEqual(Candidate.objects.get(email='devika.sharma@example.com').name, 'Devika Sharma')
        rohan = Candidate.objects.get(email='rohan.mehta@example.com')
        self.assertEqual((rohan.stage, rohan.notice_period_days), ('Applied', 0))

    def test_candidate_and_job_questions_are_grounded(self):
        interview = self.ask('Show candidates in interview')
        self.assertIn('Alex Chen', interview['answer'])
        self.assertEqual(interview['sources'][0]['label'], 'Candidate records')
        self.assertIn('Alex Chen', self.ask('Who can join within 7 days?')['answer'])
        self.assertIn('Backend Engineer', self.ask('Which jobs are open?')['answer'])
        unknown = self.ask('What is the weather on Mars?')
        self.assertIn("I don't know", unknown['answer'])
        self.assertEqual(unknown['sources'], [])

    def test_policy_uploads_and_citations(self):
        self.client.force_authenticate(self.staff)
        pdf = PdfWriter()
        page = pdf.add_blank_page(width=320, height=200)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf 20 100 Td (Mentorship begins on Friday.) Tj ET')
        page[NameObject('/Contents')] = stream
        content = io.BytesIO()
        pdf.write(content)

        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            self.assertEqual(self.upload('/api/documents/', 'leave.txt', b'Annual leave is 20 days.').status_code, 201)
            self.assertEqual(self.upload('/api/documents/', 'mentorship.pdf', content.getvalue()).status_code, 201)
            for question, excerpt, source in (
                ('What does our policy say about annual leave?', 'Annual leave is 20 days.', 'leave.txt'),
                ('When does mentorship begin?', 'Mentorship begins on Friday.', 'mentorship.pdf'),
            ):
                with self.subTest(question=question):
                    reply = self.ask(question)
                    self.assertIn(excerpt, reply['answer'])
                    self.assertEqual(reply['sources'][0]['label'], source)
            self.assertIn("I don't know", self.ask('What does the policy say about office parking?')['answer'])
            self.assertEqual(self.upload('/api/documents/', 'empty.txt', b'  ').status_code, 400)

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.urllib.request.urlopen')
    def test_optional_llm_gets_retrieved_context(self, urlopen):
        urlopen.return_value.__enter__.return_value = io.BytesIO(json.dumps({
            'choices': [{'message': {'content': 'Alex is available. [Candidate records]'}}],
        }).encode())
        reply = self.ask('Who can join soon?')
        payload = json.loads(urlopen.call_args.args[0].data)
        self.assertIn('Alex Chen', payload['messages'][1]['content'])
        self.assertNotIn('alex@example.com', payload['messages'][1]['content'])
        self.assertEqual(reply['mode'], 'groq')
        self.assertEqual(reply['sources'][0]['label'], 'Candidate records')
        urlopen.reset_mock()
        self.assertIn("I don't know", self.ask('What is the weather on Mars?')['answer'])
        urlopen.assert_not_called()

    def test_stage_changes_require_staff_proposal_and_confirmation(self):
        self.client.force_authenticate(self.viewer)
        self.assertIsNone(self.ask('Move Alex Chen to Offer')['proposal'])
        self.assertFalse(ProposedAction.objects.exists())

        self.client.force_authenticate(self.staff)
        proposal = self.ask('Move Alex Chen to Offer')['proposal']
        self.assertEqual(proposal['status'], 'Pending')
        self.assert_stage('Interview')

        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.act(proposal, 'approve').status_code, 403)
        self.client.force_authenticate(self.other_staff)
        self.assertEqual(self.act(proposal, 'approve').status_code, 404)
        self.assert_stage('Interview')

        self.client.force_authenticate(self.staff)
        self.assertEqual(self.act(proposal, 'approve').data['status'], 'Approved')
        self.assert_stage('Offer')
        self.assertEqual(self.act(proposal, 'approve').status_code, 409)

    def test_rejected_and_stale_proposals_leave_candidate_unchanged(self):
        self.client.force_authenticate(self.staff)
        proposal = self.ask('Move Alex Chen to Offer')['proposal']
        self.assertEqual(self.act(proposal, 'reject').data['status'], 'Rejected')
        self.assert_stage('Interview')

        stale = self.ask('Move Alex Chen to Offer')['proposal']
        self.client.patch(f'/api/candidates/{self.candidate.id}/', {'stage': 'Screening'}, format='json')
        self.assertEqual(self.act(stale, 'approve').status_code, 409)
        self.assert_stage('Screening')
        self.assertEqual(ProposedAction.objects.get(pk=stale['id']).status, 'Pending')
