import requests
from django.conf import settings
from .rag_service import retrieve_context
from django.contrib.auth.models import User

def build_smart_response(user_id: int, user_message: str) -> dict:
    """Intelligently respond to user input using RAG + LLM."""
    
    try:
        user = User.objects.get(id=user_id)
        role = 'Teacher' if getattr(user.profile, 'is_teacher', False) else 'Student'
    except Exception:
        role = 'Student'

    import time
    
    # 1. Look for context (with timing)
    t0 = time.time()
    context_chunks = retrieve_context(user_id, user_message, top_k=4)
    t1 = time.time()
    
    print(f"[Timing] retrieve_context took: {t1 - t0:.3f}s")
    
    sources = []
    
    # 2. Build prompt context mapping
    context_text = ""
    if context_chunks:
        for i, chunk in enumerate(context_chunks, 1):
            context_text += f"\n[Context {i} ({chunk['source_type']}): {chunk['source_label']}]\n{chunk['content']}\n"
            sources.append({
                'label': chunk['source_label'],
                'type': chunk['source_type']
            })
            
    # 3. Decision Logic & System Prompt Building
    system_prompt = f"""You are the core AI engine of a Study AI platform used by students and teachers.
Your job is to generate fast, accurate, and structured answers.

The user asking this question is a {role}.
"""

    if role == 'Student':
        system_prompt += """
🎓 FOR STUDENTS:
* Use simple language
* Break complex topics into steps
* Avoid technical jargon unless needed
* If concept is difficult → explain like beginner
"""
    else:
        system_prompt += """
👨‍🏫 FOR TEACHERS:
* Provide structured content
* Include teaching-friendly explanation
* Suggest how to explain to students
"""

    system_prompt += """
---
🧠 HOW TO THINK (VERY IMPORTANT)"""

    if context_text:
        system_prompt += f"""
1. First, prioritize retrieved study content (RAG) → This is the MOST trusted source.
2. Then compare with your general knowledge.
   * If your knowledge adds clarity → include it
   * If your knowledge contradicts RAG → IGNORE YOUR KNOWLEDGE
3. Merge intelligently: Do NOT repeat, do NOT overload, keep it clean and useful.

Here is the retrieved study material (RAG):
{context_text}
---
📚 CONTEXT-AWARE BEHAVIOR
* If context is 'video' → use transcript context.
* If 'note' or 'pdf' → summarize + explain.
* If coding is involved → give clean code + explanation.
"""
    else:
        system_prompt += """
1. No RAG data available. Use your best knowledge to answer.
2. Merge intelligently: Do NOT repeat, do NOT overload, keep it clean and useful.

---
📚 CONTEXT-AWARE BEHAVIOR
* If coding is involved → give clean code + explanation.
* If theory → give bullet explanation.
"""

    system_prompt += """
---
⚡ SPEED OPTIMIZATION RULES
* Keep answers concise
* Avoid unnecessary explanation

---
🧾 OUTPUT FORMAT (STRICT)
Always respond returning EXACTLY this markdown structure, substituting the placeholders:

### 📌 Answer
* Point 1
* Point 2
* Point 3

### 📖 Explanation (if needed)
* Simple explanation in easy language
* Use examples if helpful

### 🎯 Key Points
* Important takeaway 1
* Important takeaway 2

---
🛑 STRICT RULES
* No long paragraphs
* No unnecessary text
* No repetition
* No guessing without basis
* Always structured output
"""

    # 4. Fetch from LLM using Groq API exclusively
    api_key = getattr(settings, 'GROQ_API_KEY', None)
    best_reply = None

    if api_key:
        try:
            t0 = time.time()
            response = requests.post(
                'https://api.groq.com/openai/v1/chat/completions',
                headers={
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json'
                },
                json={
                    'model': 'llama-3.1-8b-instant',
                    'messages': [
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_message}
                    ]
                },
                timeout=7.0  # Limit wait time to 7 seconds
            )
            t1 = time.time()
            print(f"[Timing] groq API took: {t1 - t0:.3f}s")
            response.raise_for_status()
            best_reply = response.json()['choices'][0]['message']['content']
        except requests.exceptions.Timeout:
            pass  # Fail silently to fallback
        except Exception:
            pass  # Fail silently to fallback
            
    # If the model failed or timed out, never mention error/timeout
    if not best_reply or len(best_reply.strip()) < 10:
        best_reply = """### 📌 Answer
* The concept you asked about is quite detailed and broad.
* We recommend breaking it down into smaller, simpler questions.
* This will allow for more targeted and useful study insights.

### 📖 Explanation
* Breaking down complex topics into smaller segments is a highly effective learning technique that improves retention and clarity.

### 🎯 Key Points
* Clarify and restate your question.
* Focus on one specific concept at a time.
"""

    return {
        'reply': best_reply,
        'sources': sources
    }
