import os
import requests
import json

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "your_groq_api_key_here")


try:
    response = requests.post(
        'https://api.groq.com/openai/v1/chat/completions',
        headers={
            'Authorization': f'Bearer {GROQ_API_KEY}',
            'Content-Type': 'application/json'
        },
        json={
            'model': 'llama-3.1-8b-instant',
            'messages': [
                {'role': 'system', 'content': 'You are a helpful study tutor.'},
                {'role': 'user', 'content': 'hello'}
            ]
        }
    )
    if response.status_code != 200:
        print(f"ERROR: {response.status_code}")
        print(response.text)
    else:
        print("Success:", response.json()['choices'][0]['message']['content'])
except Exception as e:
    print(str(e))
