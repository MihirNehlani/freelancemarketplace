import os
import re
import json
import requests
from django.conf import settings
from ai.models import AIUsageLog

GEMINI_MODELS = [
    'gemini-2.5-flash',
    'gemini-2.0-flash',
    'gemini-1.5-flash',
    'gemini-1.5-pro',
    'gemini-flash-latest',
    'gemini-flash-lite-latest',
    'gemma-4-31b-it',
]


def extract_json(raw_text):
    """
    Robust JSON extractor from LLM text responses.
    """
    if not raw_text:
        return None

    cleaned = raw_text.strip()
    # Strip markdown code blocks
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'```\s*$', '', cleaned, flags=re.MULTILINE).strip()

    # Direct parse attempt
    try:
        data = json.loads(cleaned, strict=False)
        if isinstance(data, (dict, list)):
            return data
    except Exception:
        pass

    # Extract outermost { ... }
    match = re.search(r'(\{[\s\S]*\})', cleaned)
    if match:
        json_str = match.group(1)
        json_str = re.sub(r',\s*([\}\]])', r'\1', json_str)
        try:
            data = json.loads(json_str, strict=False)
            if isinstance(data, dict):
                return data
        except Exception:
            pass

    # Extract outermost [ ... ]
    match_arr = re.search(r'(\[[\s\S]*\])', cleaned)
    if match_arr:
        json_str = match_arr.group(1)
        json_str = re.sub(r',\s*\]', ']', json_str)
        try:
            data = json.loads(json_str, strict=False)
            if isinstance(data, list):
                return data
        except Exception:
            pass

    return None


class GeminiClient:
    """
    Client for interacting with Google Gemini API securely on the backend.
    """

    @classmethod
    def get_api_key(cls):
        return getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')

    @classmethod
    def generate_text(cls, prompt, system_instruction=None, temperature=0.7, max_tokens=1024, user=None, feature='general'):
        api_key = cls.get_api_key()
        if not api_key:
            return None

        payload = {
            'contents': [{
                'role': 'user',
                'parts': [{'text': prompt}]
            }],
            'generationConfig': {
                'temperature': temperature,
                'maxOutputTokens': max_tokens,
            }
        }

        if system_instruction:
            payload['system_instruction'] = {
                'parts': [{'text': system_instruction}]
            }

        reply = None
        for model_name in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=6)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts and 'text' in parts[0]:
                            reply = parts[0]['text'].strip()
                            # Track usage
                            if user and user.is_authenticated:
                                usage_meta = result.get('usageMetadata', {})
                                tokens = usage_meta.get('totalTokenCount', len(prompt.split()) + len(reply.split()))
                                AIUsageLog.objects.create(
                                    user=user,
                                    feature=feature,
                                    tokens_used=tokens,
                                    metadata={'model': model_name}
                                )
                            break
                elif resp.status_code in (400, 401, 403):
                    # Invalid API key or unauthenticated - break early
                    break
            except Exception:
                continue

        return reply

    @classmethod
    def generate_json(cls, prompt, system_instruction=None, temperature=0.3, max_tokens=2048, user=None, feature='general'):
        api_key = cls.get_api_key()
        if not api_key:
            return None

        payload = {
            'contents': [{
                'role': 'user',
                'parts': [{'text': prompt}]
            }],
            'generationConfig': {
                'temperature': temperature,
                'maxOutputTokens': max_tokens,
                'responseMimeType': 'application/json'
            }
        }

        if system_instruction:
            payload['system_instruction'] = {
                'parts': [{'text': system_instruction}]
            }

        for model_name in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=6)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts and 'text' in parts[0]:
                            raw_text = parts[0]['text'].strip()
                            parsed = extract_json(raw_text)
                            if parsed is not None:
                                if user and user.is_authenticated:
                                    usage_meta = result.get('usageMetadata', {})
                                    tokens = usage_meta.get('totalTokenCount', len(prompt.split()) + 250)
                                    AIUsageLog.objects.create(
                                        user=user,
                                        feature=feature,
                                        tokens_used=tokens,
                                        metadata={'model': model_name}
                                    )
                                return parsed
                elif resp.status_code in (400, 401, 403):
                    # Invalid API key or permission denied - break early to use fallback
                    break
            except Exception:
                continue

        return None