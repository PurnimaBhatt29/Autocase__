import logging
from groq import Groq
from services.config import config

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self.groq_client = Groq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None
        self.groq_model = config.LLM_MODEL

        # Gemini fallback using new google-genai SDK
        self.gemini_client = None
        if config.GEMINI_API_KEY:
            try:
                from google import genai
                self.gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)
                self.gemini_model = config.GEMINI_MODEL
                logger.info(f"Gemini fallback initialized with model: {self.gemini_model}")
            except ImportError:
                logger.warning("google-genai not installed. Run: pip install google-genai")

    def generate_response(
        self, prompt: str, system_message: str = None, max_tokens: int = None
    ) -> str:
        # Try Groq first
        if self.groq_client:
            try:
                messages = []
                if system_message:
                    messages.append({"role": "system", "content": system_message})
                messages.append({"role": "user", "content": prompt})

                response = self.groq_client.chat.completions.create(
                    model=self.groq_model,
                    messages=messages,
                    # Lower randomness is important for source-grounded legal
                    # answers; citations and wording should be reproducible.
                    temperature=0.0,
                    max_tokens=max_tokens or 1500
                )
                logger.info("Response generated via Groq")
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Groq failed: {e}. Trying Gemini fallback...")

        # Fallback to Gemini
        if self.gemini_client:
            full_prompt = f"{system_message}\n\n{prompt}" if system_message else prompt
            candidate_models = [self.gemini_model]
            for fallback_model in ("gemini-3.6-flash", "gemini-3.5-flash-lite"):
                if fallback_model not in candidate_models:
                    candidate_models.append(fallback_model)

            last_error = None
            for model_name in candidate_models:
                try:
                    response = self.gemini_client.models.generate_content(
                        model=model_name,
                        contents=full_prompt
                    )
                    logger.info(f"Response generated via Gemini fallback ({model_name})")
                    return response.text
                except Exception as e:
                    last_error = e
                    logger.warning(f"Gemini model {model_name} failed: {e}")

            logger.error(f"Gemini fallback also failed: {last_error}")
            return f"Error generating response: Both Groq and Gemini failed. Last error: {str(last_error)}"

        return "Error: No LLM configured. Please set GROQ_API_KEY or GEMINI_API_KEY in your .env file."

    def generate_with_context(self, query: str, context: str, prompt_template: str) -> str:
        prompt = prompt_template.format(context=context, query=query)
        return self.generate_response(prompt)

    def transcribe_audio(self, audio_bytes: bytes, filename: str, content_type: str = None) -> dict:
        """Transcribe multilingual voice input without persisting the recording."""
        if not self.groq_client:
            raise RuntimeError("Voice input requires a configured GROQ_API_KEY.")
        if not audio_bytes:
            raise ValueError("The recording was empty.")

        try:
            file_payload = (filename or "autocase-query.webm", audio_bytes, content_type or "audio/webm")
            transcription = self.groq_client.audio.transcriptions.create(
                file=file_payload,
                model=config.SPEECH_TO_TEXT_MODEL,
                response_format="verbose_json",
                temperature=0.0,
                prompt=(
                    "Indian legal research query. Preserve case names, court names, "
                    "constitutional Articles, statute Sections, and citations exactly."
                ),
            )
            if hasattr(transcription, "model_dump"):
                return transcription.model_dump()
            if isinstance(transcription, dict):
                return transcription
            return {
                "text": getattr(transcription, "text", ""),
                "language": getattr(transcription, "language", None),
            }
        except Exception as exc:
            logger.error("Voice transcription failed: %s", exc)
            raise RuntimeError("Voice transcription could not be completed. Please try again.") from exc


llm_service = LLMService()
