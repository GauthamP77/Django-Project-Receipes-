import os
import google.generativeai as genai

# Configure with your Gemini API key
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    raise RuntimeError('GEMINI_API_KEY environment variable is required')

genai.configure(api_key=GEMINI_API_KEY)

# Use the correct model name
model = genai.GenerativeModel("models/gemini-1.5-flash")

# Test the model
try:
    response = model.generate_content("Reply only with: OK")
    print(response.text)
except Exception as e:
    print("ERROR:", e)
