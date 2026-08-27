import json
import logging
import requests
from django.conf import settings
from .rag_service import retrieve_context

logger = logging.getLogger(__name__)

def generate_dynamic_quiz(user_id: int, source_type: str, source_id: int, context_hint: str, level: int = 1) -> dict:
    """Uses Groq and RAG context to generate an adaptive, level-based Quiz."""
    
    if level <= 5:
        difficulty_str = "easy"
    elif level <= 15:
        difficulty_str = "medium"
    else:
        difficulty_str = "hard"

    # 1. Gather context from Chroma. We use the context_hint or the name as query.
    context_chunks = retrieve_context(user_id, context_hint, top_k=5)
    
    content = ""
    for c in context_chunks:
        content += f"{c['content']}\n"
        
    if not content:
        # Fallback if no specific chunks found
        content = f"Generate questions about the topic: {context_hint}."
        
    api_key = getattr(settings, 'GROQ_API_KEY', None)
    if not api_key:
        return {'error': 'Groq API key is missing. Cannot generate AI quiz.'}
        
    try:
        system_prompt = f"""You are the AI Quiz Engine for a Study AI platform.
Your job is to generate an interactive, engaging, and adaptive quiz experience similar to a level-based game.

Target Level: {level}
Calculated Difficulty: {difficulty_str}
Topic context: '{context_hint}'

🧠 QUESTION GENERATION RULES
* Generate EXACTLY 5 questions.
* Questions must match the target difficulty ('{difficulty_str}').
* Include Multiple Choice Questions (MCQ) with 4 options and 1 correct answer.
* Keep questions engaging, avoid repetition, and keep explanations short.

📚 REFERENCE CONTENT:
{content[:4000]}

📊 RESPONSE FORMAT (STRICT)
Always respond exactly in this JSON format (no markdown code blocks, just raw JSON):
{{
  "level": {level},
  "difficulty": "{difficulty_str}",
  "topic": "{context_hint}",
  "questions": [
    {{
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "answer": 0,
      "explanation": "short explanation"
    }}
  ]
}}"""
        
        response = requests.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
            json={
                'model': 'llama-3.1-8b-instant',
                'messages': [{'role': 'system', 'content': system_prompt}],
                'temperature': 0.7
            }
        )
        response.raise_for_status()
        reply = response.json()['choices'][0]['message']['content'].strip()
        
        if reply.startswith('```json'):
            reply = reply[7:-3].strip()
        elif reply.startswith('```'):
            reply = reply[3:-3].strip()
            
        quiz_data = json.loads(reply)
        return quiz_data
        
    except Exception as e:
        logger.error(f"Error generating quiz API: {e}")
        return {'error': str(e)}
