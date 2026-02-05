"""
ElevenLabs Client Module
Voice generation and audio processing using ElevenLabs AI.

Features:
- Text-to-speech with multiple voices and models
- Voice cloning support
- Sound effects generation
- Audio transcription (speech-to-text)
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Union
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Default voice settings
DEFAULT_VOICE_SETTINGS = {
    'stability': 0.5,
    'similarity_boost': 0.75,
    'style': 0.5,
    'use_speaker_boost': True
}

# Available models
MODELS = {
    'multilingual_v2': 'eleven_multilingual_v2',  # High quality, 29 languages
    'flash_v2_5': 'eleven_flash_v2_5',            # Ultra-low latency, 32 languages
    'turbo_v2_5': 'eleven_turbo_v2_5',            # Balanced quality/speed
    'v3': 'eleven_v3',                             # Highest quality, 74 languages
}

# Pre-made voices
VOICES = {
    'george': 'JBFqnCBsd6RMkjVDRZzb',      # Male, narrative
    'sarah': 'EXAVITQu4vr4xnSDxMaL',       # Female, soft
    'daniel': 'onwK4e9ZLuTAKqWW03F9',      # Male, authoritative
    'charlotte': 'XB0fDUnXU5powFXDhCwa',   # Female, conversational
    'brian': '9BWtsMINqrJLrRacOk9x',       # Male, American
    'lily': 'pFZP5JQG7iQjIQuC4Bku',        # Female, British
}


@dataclass
class VoiceConfig:
    """Voice configuration for TTS."""
    voice_id: str
    model_id: str = 'eleven_multilingual_v2'
    stability: float = 0.5
    similarity_boost: float = 0.75
    style: float = 0.5
    use_speaker_boost: bool = True
    language_code: Optional[str] = None


class ElevenLabsClient:
    """
    Client for ElevenLabs voice AI services.

    Usage:
        client = ElevenLabsClient()
        audio_path = client.text_to_speech(
            text="Hello, welcome to Bryzant!",
            output_path="output.mp3",
            voice="george"
        )
    """

    def __init__(self, api_key: str = None):
        """
        Initialize ElevenLabs client.

        Args:
            api_key: ElevenLabs API key. If not provided, uses ELEVENLABS_API_KEY env var.
        """
        self.api_key = api_key or os.environ.get('ELEVENLABS_API_KEY')
        self._client = None
        self._voices_cache = None

        if not self.api_key:
            logger.warning("No ElevenLabs API key provided. Set ELEVENLABS_API_KEY environment variable.")

    @property
    def client(self):
        """Lazy-load ElevenLabs client."""
        if self._client is None:
            try:
                from elevenlabs.client import ElevenLabs
                self._client = ElevenLabs(api_key=self.api_key)
            except ImportError:
                raise ImportError("elevenlabs package not installed. Run: pip install elevenlabs")
        return self._client

    def is_configured(self) -> bool:
        """Check if client is properly configured."""
        return bool(self.api_key)

    def get_voice_id(self, voice: str) -> str:
        """
        Get voice ID from name or return as-is if already an ID.

        Args:
            voice: Voice name (e.g., 'george') or voice ID

        Returns:
            Voice ID string
        """
        return VOICES.get(voice.lower(), voice)

    def get_model_id(self, model: str) -> str:
        """
        Get model ID from short name or return as-is.

        Args:
            model: Model short name (e.g., 'multilingual_v2') or full ID

        Returns:
            Model ID string
        """
        return MODELS.get(model, model)

    def list_voices(self, refresh: bool = False) -> List[Dict]:
        """
        List all available voices.

        Args:
            refresh: Force refresh from API

        Returns:
            List of voice dicts with id, name, category
        """
        if self._voices_cache and not refresh:
            return self._voices_cache

        try:
            response = self.client.voices.get_all()
            self._voices_cache = [
                {
                    'id': v.voice_id,
                    'name': v.name,
                    'category': v.category,
                    'labels': v.labels
                }
                for v in response.voices
            ]
            return self._voices_cache
        except Exception as e:
            logger.error(f"Failed to list voices: {e}")
            return []

    def text_to_speech(
        self,
        text: str,
        output_path: str,
        voice: str = 'george',
        model: str = 'multilingual_v2',
        voice_settings: Dict = None,
        language_code: str = None
    ) -> Optional[str]:
        """
        Convert text to speech and save to file.

        Args:
            text: Text to convert to speech
            output_path: Path to save audio file (mp3)
            voice: Voice name or ID
            model: Model name or ID
            voice_settings: Optional voice settings override
            language_code: Optional ISO 639-1 language code (e.g., 'de', 'en')

        Returns:
            Output path if successful, None otherwise
        """
        if not self.is_configured():
            logger.error("ElevenLabs not configured")
            return None

        if not text or not text.strip():
            logger.warning("Empty text provided")
            return None

        try:
            from elevenlabs import VoiceSettings

            voice_id = self.get_voice_id(voice)
            model_id = self.get_model_id(model)

            # Build voice settings
            settings = {**DEFAULT_VOICE_SETTINGS, **(voice_settings or {})}
            vs = VoiceSettings(
                stability=settings['stability'],
                similarity_boost=settings['similarity_boost'],
                style=settings.get('style', 0.5),
                use_speaker_boost=settings.get('use_speaker_boost', True)
            )

            # Build request kwargs
            kwargs = {
                'text': text,
                'voice_id': voice_id,
                'model_id': model_id,
                'voice_settings': vs
            }

            if language_code:
                kwargs['language_code'] = language_code

            logger.info(f"Generating speech: {len(text)} chars, voice={voice}, model={model}")

            # Generate audio
            audio = self.client.text_to_speech.convert(**kwargs)

            # Ensure output directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            # Write audio to file
            with open(output_path, 'wb') as f:
                for chunk in audio:
                    f.write(chunk)

            logger.info(f"Audio saved to: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Text-to-speech failed: {e}")
            return None

    def generate_voiceover(
        self,
        texts: Dict[str, str],
        output_dir: str,
        voice: str = 'george',
        model: str = 'multilingual_v2',
        language_code: str = None
    ) -> Dict[str, str]:
        """
        Generate multiple voiceover files from a dict of texts.

        Args:
            texts: Dict mapping names to text content
                   e.g., {'hook': 'Welcome!', 'cta': 'Follow for more'}
            output_dir: Directory to save audio files
            voice: Voice name or ID
            model: Model name or ID
            language_code: Optional language code

        Returns:
            Dict mapping names to output file paths
        """
        results = {}

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        for name, text in texts.items():
            if not text:
                continue

            output_path = os.path.join(output_dir, f"{name}.mp3")
            result = self.text_to_speech(
                text=text,
                output_path=output_path,
                voice=voice,
                model=model,
                language_code=language_code
            )

            if result:
                results[name] = result

        return results

    def generate_sound_effect(
        self,
        prompt: str,
        output_path: str,
        duration_seconds: float = None,
        prompt_influence: float = 0.3
    ) -> Optional[str]:
        """
        Generate a sound effect from a text description.

        Args:
            prompt: Description of the sound effect
            output_path: Path to save audio file
            duration_seconds: Optional duration (0.5 to 22 seconds)
            prompt_influence: How closely to follow the prompt (0.0 to 1.0)

        Returns:
            Output path if successful, None otherwise
        """
        if not self.is_configured():
            logger.error("ElevenLabs not configured")
            return None

        try:
            logger.info(f"Generating sound effect: {prompt[:50]}...")

            kwargs = {
                'text': prompt,
                'prompt_influence': prompt_influence
            }

            if duration_seconds:
                kwargs['duration_seconds'] = min(max(duration_seconds, 0.5), 22)

            audio = self.client.text_to_sound_effects.convert(**kwargs)

            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'wb') as f:
                for chunk in audio:
                    f.write(chunk)

            logger.info(f"Sound effect saved to: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Sound effect generation failed: {e}")
            return None

    def transcribe_audio(
        self,
        audio_path: str,
        language_code: str = None
    ) -> Optional[Dict]:
        """
        Transcribe audio file to text.

        Args:
            audio_path: Path to audio file
            language_code: Optional language code hint

        Returns:
            Dict with 'text' and 'words' (with timing) if successful
        """
        if not self.is_configured():
            logger.error("ElevenLabs not configured")
            return None

        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return None

        try:
            logger.info(f"Transcribing: {audio_path}")

            with open(audio_path, 'rb') as f:
                result = self.client.speech_to_text.convert(
                    file=f,
                    model_id='scribe_v1',
                    language_code=language_code
                )

            return {
                'text': result.text,
                'words': [
                    {
                        'text': w.text,
                        'start': w.start,
                        'end': w.end
                    }
                    for w in (result.words or [])
                ]
            }

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return None

    def get_character_usage(self) -> Optional[Dict]:
        """
        Get current character usage and limits.

        Returns:
            Dict with 'character_count', 'character_limit', 'remaining'
        """
        try:
            user = self.client.user.get()
            subscription = user.subscription

            return {
                'character_count': subscription.character_count,
                'character_limit': subscription.character_limit,
                'remaining': subscription.character_limit - subscription.character_count,
                'tier': subscription.tier
            }
        except Exception as e:
            logger.error(f"Failed to get usage: {e}")
            return None


# Convenience function for quick TTS
def quick_tts(text: str, output_path: str, voice: str = 'george') -> Optional[str]:
    """
    Quick text-to-speech conversion.

    Args:
        text: Text to convert
        output_path: Output file path
        voice: Voice name

    Returns:
        Output path if successful
    """
    client = ElevenLabsClient()
    return client.text_to_speech(text, output_path, voice)
