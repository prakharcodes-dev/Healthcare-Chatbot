import unittest
from unittest.mock import patch

import httpx

from backend.services import ai_service_client as client


class AIServiceClientTests(unittest.TestCase):
    def test_production_rejects_localhost(self):
        with patch.object(client, 'AI_SERVICE_API_KEY', 'test'), \
             patch.object(client, 'AI_SERVICE_URL', 'http://127.0.0.1:8000'), \
             patch.dict('os.environ', {'APP_ENV': 'production'}), \
             patch.object(client.httpx, 'post') as post:
            result = client.get_ai_response('General health question')
            self.assertFalse(result['success'])
            self.assertIn('configured', result['error'])
            post.assert_not_called()

    def test_connection_and_json_errors_are_distinguished(self):
        with patch.object(client, 'AI_SERVICE_API_KEY', 'test'), \
             patch.object(client, 'AI_SERVICE_URL', 'https://example.com'), \
             patch.object(client.httpx, 'post') as post:
            post.side_effect = httpx.ConnectError('connection failed')
            self.assertIn('unavailable', client.get_ai_response('Question')['error'])
            post.side_effect = None
            post.return_value = httpx.Response(200, text='invalid', request=httpx.Request('POST', 'https://example.com/chat'))
            self.assertIn('invalid response', client.get_ai_response('Question')['error'])

    def test_success_uses_configured_endpoint(self):
        with patch.object(client, 'AI_SERVICE_API_KEY', 'test'), \
             patch.object(client, 'AI_SERVICE_URL', 'https://example.com'), \
             patch.object(client.httpx, 'post') as post:
            post.return_value = httpx.Response(200, json={'response': 'Answer'}, request=httpx.Request('POST', 'https://example.com/chat'))
            self.assertTrue(client.get_ai_response('Question')['success'])
            self.assertEqual(post.call_args.args[0], 'https://example.com/chat')
            self.assertEqual(post.call_args.kwargs['headers']['x-api-key'], 'test')
