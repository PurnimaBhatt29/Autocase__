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

    def generate_response(self, prompt: str, system_message: str = None) -> str:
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
                    temperature=0.3,
                    max_tokens=2048
                )
                logger.info("Response generated via Groq")
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Groq failed: {e}. Trying Gemini fallback...")

        # Fallback to Gemini
        if self.gemini_client:
            try:
                full_prompt = f"{system_message}\n\n{prompt}" if system_message else prompt
                response = self.gemini_client.models.generate_content(
                    model=self.gemini_model,
                    contents=full_prompt
                )
                logger.info("Response generated via Gemini (fallback)")
                return response.text
            except Exception as e:
                logger.error(f"Gemini fallback also failed: {e}")
                return f"Error generating response: Both Groq and Gemini failed. Last error: {str(e)}"

        return "Error: No LLM configured. Please set GROQ_API_KEY or GEMINI_API_KEY in your .env file."

    def generate_with_context(self, query: str, context: str, prompt_template: str) -> str:
        prompt = prompt_template.format(context=context, query=query)
        return self.generate_response(prompt)


llm_service = LLMService()
