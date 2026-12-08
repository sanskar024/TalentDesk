import io
import json
from urllib.error import HTTPError
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from rest_framework.test import APIClient, APITestCase

from .models import Candidate, Job, PolicyDocument, ProposedAction


class WorkspaceTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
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

    def act(self, proposal, action, client=None):
        client = client or self.client
        return client.post(f'/api/actions/{proposal["id"]}/{action}/', {
            'confirmation_token': proposal.get('confirmation_token'),
        }, format='json')

    def assert_stage(self, stage):
        self.candidate.refresh_from_db()
        self.assertEqual(self.candidate.stage, stage)

    def test_local_browser_can_write_with_csrf_token(self):
        browser = APIClient(enforce_csrf_checks=True)
        self.assertEqual(browser.get('/api/metrics/').status_code, 200)
        origin = 'http://127.0.0.1:5173'
        job = {'title': 'Local browser job'}
        self.assertEqual(browser.post('/api/jobs/', job, format='json', HTTP_ORIGIN=origin).status_code, 403)
        response = browser.post('/api/jobs/', job, format='json', HTTP_ORIGIN=origin,
                                HTTP_X_CSRFTOKEN=browser.cookies['csrftoken'].value)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['title'], job['title'])

    def test_candidate_and_job_crud(self):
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

    def test_missing_key_reports_setup_error(self):
        reply = self.client.post('/api/chat/', {'message': 'Hello'}, format='json')
        self.assertEqual(reply.status_code, 503)
        self.assertIn('GROQ_API_KEY', reply.data['error'])

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.urllib.request.urlopen')
    def test_policy_uploads_and_citations(self, urlopen):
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
                    def completion(request, timeout):
                        self.assertEqual(request.get_header('User-agent'), 'TalentDesk/1.0')
                        messages = json.loads(request.data)['messages']
                        payload = json.loads(messages[1]['content'])
                        self.assertEqual(payload['question'], question)
                        self.assertNotIn('Alex Chen', messages[1]['content'])
                        idx = next(i for i, entry in enumerate(payload['passages']) if entry['title'] == source)
                        output = {'answer': excerpt, 'evidence': [{'passage': idx, 'quote': excerpt}]}
                        return io.BytesIO(json.dumps({'choices': [{'message': {'content': json.dumps(output)}}]}).encode())
                    urlopen.side_effect = completion
                    reply = self.ask(question)
                    self.assertEqual(reply['answer'], excerpt)
                    self.assertEqual(reply['sources'], [{'label': source, 'detail': excerpt}])
            self.assertEqual(self.upload('/api/documents/', 'empty.txt', b'  ').status_code, 400)

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.groq_answer')
    def test_policy_text_without_file_can_be_cited(self, groq):
        quote = 'Requests go to the team lead.'
        PolicyDocument.objects.create(name='People policy · sample', extracted_text=quote)
        groq.return_value = {'answer': quote, 'evidence': [{'passage': 0, 'quote': quote}]}
        reply = self.ask('what is eave policy')
        self.assertEqual(groq.call_args.args[3], [{'title': 'People policy · sample', 'text': quote}])
        self.assertEqual(reply['sources'], [{'label': 'People policy · sample', 'detail': quote}])

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.groq_answer')
    def test_unsupported_questions_return_no(self, groq):
        PolicyDocument.objects.create(name='Guide', file='policies/guide.txt', extracted_text='Orientation takes one day.')
        groq.return_value = {'answer': 'No', 'evidence': []}
        for question in ('What is the weather?', 'Who can join soon?'):
            self.assertEqual(self.ask(question)['answer'], 'No')
        self.assertEqual(groq.call_count, 2)
        groq.return_value = {'answer': 'Seven days.', 'evidence': [{'passage': 0, 'quote': 'Seven days.'}]}
        self.assertEqual(self.ask('How long?')['sources'], [])
        self.assertEqual(self.ask('How long?')['answer'], 'No')

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.groq_answer')
    def test_greeting_comes_from_model_even_before_upload(self, groq):
        groq.return_value = {'kind': 'social', 'answer': 'Hello from the test model!', 'evidence': []}
        reply = self.ask('hii')
        self.assertEqual(reply['answer'], 'Hello from the test model!')
        self.assertEqual(reply['mode'], 'groq')
        self.assertEqual(groq.call_args.args[3], [])

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.groq_answer')
    def test_followup_can_find_an_answer_in_a_later_batch(self, groq):
        PolicyDocument.objects.create(name='Handbook', file='policies/handbook.txt', extracted_text='a' * 18000 + ' Apply by Friday.')
        groq.side_effect = [
            {'answer': 'No', 'evidence': []},
            {'answer': 'Apply by Friday.', 'evidence': [{'passage': 0, 'quote': 'Apply by Friday.'}]},
        ]
        history = [{'role': 'user', 'text': 'When can I apply?'}]
        reply = self.client.post('/api/chat/', {'message': 'What is the deadline?', 'history': history}, format='json')
        self.assertEqual(reply.data['answer'], 'Apply by Friday.')
        self.assertEqual(groq.call_args.args[2], history)

    @patch.dict(os.environ, {'GROQ_API_KEY': 'fixture-key'})
    @patch('recruitment.assistant.urllib.request.urlopen')
    def test_provider_failure_reports_error(self, urlopen):
        PolicyDocument.objects.create(name='Guide', file='policies/guide.txt', extracted_text='Orientation takes one day.')
        urlopen.side_effect = HTTPError('https://api.groq.com', 401, 'Unauthorized', {}, None)
        response = self.client.post('/api/chat/', {'message': 'How long is orientation?'}, format='json')
        self.assertEqual(response.status_code, 503)
        self.assertIn('Groq denied access', response.data['error'])

    def test_stage_changes_require_proposal_and_same_browser_confirmation(self):
        proposal = self.ask('Move Alex Chen to Offer')['proposal']
        self.assertEqual(proposal['status'], 'Pending')
        self.assert_stage('Interview')

        self.assertEqual(self.act({'id': proposal['id']}, 'approve').status_code, 403)
        other_browser = APIClient()
        other_browser.post('/api/chat/', {'message': 'Move Alex Chen to Hired'}, format='json')
        self.assertEqual(self.act(proposal, 'approve', client=other_browser).status_code, 403)
        self.assertEqual(self.act(proposal, 'reject', client=other_browser).status_code, 403)
        self.assert_stage('Interview')

        self.assertEqual(self.act(proposal, 'approve').data['status'], 'Approved')
        self.assert_stage('Offer')
        self.assertEqual(self.act(proposal, 'approve').status_code, 409)

    def test_rejected_and_stale_proposals_leave_candidate_unchanged(self):
        proposal = self.ask('Move Alex Chen to Offer')['proposal']
        self.assertEqual(self.act(proposal, 'reject').data['status'], 'Rejected')
        self.assert_stage('Interview')

        stale = self.ask('Move Alex Chen to Offer')['proposal']
        self.client.patch(f'/api/candidates/{self.candidate.id}/', {'stage': 'Screening'}, format='json')
        self.assertEqual(self.act(stale, 'approve').status_code, 409)
        self.assert_stage('Screening')
        self.assertEqual(ProposedAction.objects.get(pk=stale['id']).status, 'Pending')
