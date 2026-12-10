import json
from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .ai.contracts import AIResponseError, AIUnavailable, GenerationRequest, PresentationDraft
from .ai.ollama import OllamaPresentationGenerator
from .models import Presentation


SAMPLE_OUTPUT = {
    'title': 'Pilot participation',
    'source_gaps': [],
    'slides': [{
        'slide_number': 1,
        'title': 'Pilot participation',
        'main_message': 'Participation increased from 20 to 35 people.',
        'content_points': ['The pilot reached 35 people, up from 20.'],
        'supporting_evidence': ['Participation increased from 20 to 35 people.'],
        'recommended_visual': 'Consider a simple bar chart comparing the two supplied figures.',
        'suggested_layout': 'Use a headline with the two figures side by side.',
    }],
}
SOURCE = 'Participation increased from 20 to 35 people.'


class TestPresentationGenerator:
    def generate(self, request):
        return PresentationDraft.from_json(json.dumps(SAMPLE_OUTPUT), request.content)


class PresentationGenerationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='structured-test-user', password='test-only-password'
        )
        self.client.force_login(self.user)

    @override_settings(SELAH_AI_PROVIDER='presentations.tests.TestPresentationGenerator')
    def test_generation_saves_structured_deck_and_viewer_renders_it(self):
        response = self.client.post(reverse('generate_presentation'), {
            'title': '',
            'content': SOURCE,
        })
        presentation = Presentation.objects.get(owner=self.user)

        self.assertRedirects(response, reverse('presentation_view', args=[presentation.pk]))
        self.assertEqual(presentation.title, 'Pilot participation')
        self.assertEqual(presentation.slides['schema_version'], '1.0')
        self.assertEqual(presentation.slides['slides'][0]['slide_number'], 1)

        viewer = self.client.get(reverse('presentation_view', args=[presentation.pk]))
        self.assertContains(viewer, 'Participation increased from 20 to 35 people.')
        self.assertContains(viewer, 'Supporting evidence')
        self.assertContains(viewer, 'simple bar chart')

        library = self.client.get(reverse('previous_presentations'))
        self.assertContains(library, 'Participation increased from 20 to 35 people.')
        self.assertContains(library, '1 SLIDE')

    def test_legacy_string_slides_still_render(self):
        presentation = Presentation.objects.create(
            owner=self.user, title='Older deck', content='Opening\nClosing', slides=['Opening\nClosing']
        )
        response = self.client.get(reverse('presentation_view', args=[presentation.pk]))
        self.assertContains(response, 'Opening')
        self.assertContains(response, 'Closing')

    def test_invalid_provider_output_is_not_saved(self):
        with patch('presentations.views.generate_presentation_draft', side_effect=AIResponseError('Invalid response')):
            response = self.client.post(reverse('generate_presentation'), {'content': SOURCE})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid response')
        self.assertFalse(Presentation.objects.filter(owner=self.user).exists())


class StructuredResponseValidationTests(SimpleTestCase):
    def test_rejects_invented_numeric_claims(self):
        bad_output = json.loads(json.dumps(SAMPLE_OUTPUT))
        bad_output['slides'][0]['content_points'] = ['Participation reached 40 people.']
        with self.assertRaises(AIResponseError):
            PresentationDraft.from_json(json.dumps(bad_output), SOURCE)

    def test_rejects_evidence_not_found_in_source(self):
        bad_output = json.loads(json.dumps(SAMPLE_OUTPUT))
        bad_output['slides'][0]['supporting_evidence'] = ['A different source statement.']
        with self.assertRaises(AIResponseError):
            PresentationDraft.from_json(json.dumps(bad_output), SOURCE)

    def test_malformed_source_note_fails_validation_cleanly(self):
        bad_output = json.loads(json.dumps(SAMPLE_OUTPUT))
        bad_output['source_gaps'] = [{'kind': [], 'description': 'Invalid', 'source_evidence': []}]
        with self.assertRaises(AIResponseError):
            PresentationDraft.from_json(json.dumps(bad_output), SOURCE)


class OllamaAdapterTests(SimpleTestCase):
    def test_posts_schema_to_local_ollama_and_parses_structured_response(self):
        patcher = patch('presentations.ai.ollama.urlopen')
        mock_response = patcher.start()
        self.addCleanup(patcher.stop)
        mock_response.return_value.__enter__.return_value.read.return_value = json.dumps({
            'response': json.dumps(SAMPLE_OUTPUT),
        }).encode('utf-8')

        with patch.dict('os.environ', {
            'SELAH_OLLAMA_URL': 'http://127.0.0.1:11434',
            'SELAH_OLLAMA_MODEL': 'qwen3:4b',
            'SELAH_OLLAMA_TIMEOUT': '180',
        }):
            generator = OllamaPresentationGenerator()
            draft = generator.generate(GenerationRequest(SOURCE))
        request = mock_response.call_args.args[0]
        sent = json.loads(request.data.decode('utf-8'))

        self.assertEqual(request.full_url, 'http://127.0.0.1:11434/api/generate')
        self.assertEqual(sent['model'], 'qwen3:4b')
        self.assertIn('source_gaps', sent['format']['required'])
        self.assertEqual(draft.slides[0]['slide_number'], 1)

    def test_connection_failure_is_reported_as_unavailable(self):
        with patch('presentations.ai.ollama.urlopen', side_effect=URLError('offline')):
            with self.assertRaisesMessage(AIUnavailable, 'Could not reach local Ollama'):
                OllamaPresentationGenerator().generate(GenerationRequest(SOURCE))
