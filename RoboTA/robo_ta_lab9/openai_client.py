from openai import OpenAI

from .config import OPENAI_API_KEY

# The API key is intentionally loaded only from the environment.
# Set OPENAI_API_KEY before starting the Flask app.
client = OpenAI(api_key=OPENAI_API_KEY)
