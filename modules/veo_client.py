"""
Google Veo Video Generation Client
Generates videos using Google's Veo 2.0 model via Gemini API
"""

import os
import time
import logging
import requests
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class VeoClient:
    """Google Veo video generation client"""

    def __init__(self, api_key: str = None):
        """Initialize Veo client with Gemini API key"""
        self.api_key = api_key or os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

        if not self.api_key:
            logger.warning("Google/Gemini API key not configured for Veo - video generation disabled")
        else:
            logger.info(f"Veo client initialized with API key: {self.api_key[:10]}...")

    def list_models(self) -> Dict:
        """List available models to find correct Veo model names"""
        if not self.api_key:
            return {'success': False, 'error': 'API key not configured'}

        try:
            url = f"{self.base_url}/models?key={self.api_key}"
            response = requests.get(url, timeout=30)

            if response.status_code == 200:
                result = response.json()
                models = result.get('models', [])
                veo_models = [m for m in models if 'veo' in m.get('name', '').lower()]
                logger.info(f"Available Veo models: {[m.get('name') for m in veo_models]}")
                return {'success': True, 'models': veo_models, 'all_models': models}
            else:
                return {'success': False, 'error': f'API error: {response.status_code}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def generate_video(self, prompt: str, duration: int = 5, aspect_ratio: str = "16:9",
                       model: str = "veo-3.1-generate-preview", output_count: int = 1, generate_audio: bool = True) -> Dict:
        """
        Generate a video using Google Veo

        Args:
            prompt: Text description of the video to generate
            duration: Video duration in seconds (5-8)
            aspect_ratio: Video aspect ratio ("16:9", "9:16", "1:1")
            model: Model to use (veo-3.1-generate-preview, veo-3.0-generate-preview)
            output_count: Number of videos to generate (1-4)

        Returns:
            Dict with success status, video_url, or error
        """
        logger.info("=" * 50)
        logger.info("Veo Video Generation Request")
        logger.info(f"API Key configured: {bool(self.api_key)}")
        logger.info(f"Model: {model}, Aspect Ratio: {aspect_ratio}, Count: {output_count}")

        if not self.api_key:
            return {
                'success': False,
                'error': 'Google API key not configured. Add GOOGLE_API_KEY to .env file.'
            }

        try:
            # Use the specified model
            url = f"{self.base_url}/models/{model}:predictLongRunning?key={self.api_key}"

            # Build payload
            # Duration requirements differ by model:
            # - Veo 2.0: 5-8 seconds
            # - Veo 3.x: 4, 6, or 8 seconds
            if "veo-2" in model:
                duration_val = min(max(duration, 5), 8)
            else:
                valid_durations = [4, 6, 8]
                duration_val = min(valid_durations, key=lambda x: abs(x - duration))

            payload = {
                "instances": [
                    {
                        "prompt": prompt
                    }
                ],
                "parameters": {
                    "aspectRatio": aspect_ratio,
                    "durationSeconds": duration_val
                }
            }

            # Veo 3.1 generates audio natively - no parameter needed
            # Veo 3.0 may support generateAudio parameter
            if "veo-3.0" in model and generate_audio:
                payload["parameters"]["generateAudio"] = True
                logger.info("Audio generation enabled for Veo 3.0")
            elif "veo-3.1" in model:
                logger.info("Veo 3.1 generates audio natively (no parameter needed)")

            # Add sampleCount for multiple outputs if supported (not Veo 3.1)
            if output_count > 1 and "veo-3.1" not in model:
                payload["parameters"]["sampleCount"] = min(output_count, 4)
            elif "veo-3.1" in model and output_count > 1:
                logger.warning("Veo 3.1 only supports 1 video at a time, ignoring output_count")

            logger.info(f"Generating video with prompt: {prompt[:100]}...")

            response = requests.post(
                url,
                headers={'Content-Type': 'application/json'},
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                operation_name = result.get('name')

                if operation_name:
                    logger.info(f"Video generation started: {operation_name}")
                    return self._poll_operation(operation_name)
                else:
                    return {'success': False, 'error': 'No operation name returned'}
            else:
                error_msg = response.text
                logger.error(f"Veo API error: {response.status_code} - {error_msg}")
                return {'success': False, 'error': f'API error: {response.status_code}'}

        except requests.exceptions.Timeout:
            return {'success': False, 'error': 'Request timed out'}
        except Exception as e:
            logger.error(f"Error generating video: {e}")
            return {'success': False, 'error': str(e)}

    def _poll_operation(self, operation_name: str, max_attempts: int = 60) -> Dict:
        """Poll a long-running operation for completion"""
        url = f"{self.base_url}/{operation_name}?key={self.api_key}"

        for attempt in range(max_attempts):
            try:
                logger.info(f"Polling attempt {attempt + 1}/{max_attempts}...")
                response = requests.get(url, timeout=30)

                if response.status_code != 200:
                    logger.error(f"Poll error: {response.status_code}")
                    return {'success': False, 'error': f'Polling failed: {response.status_code}'}

                result = response.json()

                if result.get('done'):
                    logger.info("Operation completed!")

                    if 'error' in result:
                        error_msg = result['error'].get('message', 'Unknown error')
                        logger.error(f"Generation failed: {error_msg}")
                        return {'success': False, 'error': error_msg}

                    # Extract video URL from response
                    response_data = result.get('response', {})
                    video_response = response_data.get('generateVideoResponse', {})
                    samples = video_response.get('generatedSamples', [])

                    # Check for content filtering (RAI = Responsible AI)
                    rai_filtered_count = video_response.get('raiMediaFilteredCount', 0)
                    rai_filtered_reasons = video_response.get('raiMediaFilteredReasons', [])

                    if rai_filtered_count > 0 and rai_filtered_reasons:
                        error_msg = rai_filtered_reasons[0] if rai_filtered_reasons else 'Content was filtered by safety policies'
                        logger.warning(f"Video filtered by safety policies: {error_msg}")
                        return {
                            'success': False,
                            'error': error_msg,
                            'error_type': 'content_policy',
                            'filtered_count': rai_filtered_count,
                            'all_reasons': rai_filtered_reasons
                        }

                    if samples:
                        video_uri = samples[0].get('video', {}).get('uri')
                        if video_uri:
                            # Add API key to download URL
                            if '?' in video_uri:
                                video_url = f"{video_uri}&key={self.api_key}"
                            else:
                                video_url = f"{video_uri}?key={self.api_key}"

                            logger.info(f"Video generated successfully: {video_uri}")
                            return {
                                'success': True,
                                'video_url': video_url,
                                'all_videos': [s.get('video', {}).get('uri') for s in samples]
                            }

                    logger.warning(f"Unexpected response format: {result}")
                    return {'success': False, 'error': 'No video generated - unknown reason', 'response': result}

                # Not done yet, wait
                time.sleep(10)

            except Exception as e:
                logger.error(f"Error polling operation: {e}")
                time.sleep(10)

        return {'success': False, 'error': 'Video generation timed out'}

    def generate_video_from_content(self, content: str, title: str = "",
                                     aspect_ratio: str = "16:9", model: str = "veo-3.1-generate-preview",
                                     output_count: int = 1, generate_audio: bool = True) -> Dict:
        """Generate a video prompt from content and create video"""
        prompt = self._create_video_prompt(content, title)
        return self.generate_video(prompt, aspect_ratio=aspect_ratio, model=model,
                                   output_count=output_count, generate_audio=generate_audio)

    def _create_video_prompt(self, content: str, title: str = "") -> str:
        """Create an optimized video prompt from content"""
        text = f"{title}. {content}" if title else content
        text = text[:500]

        prompt = f"""Create a professional, cinematic video visualization for this content:

{text}

Style: Modern, clean, professional. Suitable for LinkedIn/business context.
Motion: Smooth camera movements, elegant transitions.
No text overlays or faces. Abstract or metaphorical visuals preferred."""

        return prompt[:1000]
