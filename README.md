# 🎓 StudyAI — Intelligent Digital Learning & RAG Platform

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Django](https://img.shields.io/badge/Django-6.0+-092E20.svg)
![AI Engine](https://img.shields.io/badge/Groq-Llama--3.1--8b--instant-orange.svg)
![Vector DB](https://img.shields.io/badge/ChromaDB-RAG--Vector--Search-purple.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

**StudyAI** is an advanced, full-stack AI-driven digital learning platform built with **Django**, **Groq LLMs**, and **ChromaDB Vector Search (RAG)**. It bridges the gap between students and educators by providing personalized AI tutoring, role-tailored dashboards, dynamic quiz generation, resource management, and contextual retrieval over study materials.

---

## ✨ Key Features

### 🧠 1. Context-Aware AI Tutor (RAG Powered)
* **Retrieval-Augmented Generation (RAG)**: Integrates ChromaDB to retrieve relevant sections from uploaded lecture notes, transcripts, and PDFs.
* **Role-Adaptive Responses**: Tailors explanations based on whether the user is a **Student** (step-by-step simple breakdowns) or a **Teacher** (structured lesson plans and teaching notes).
* **Groq LLaMA 3.1 Sub-Second Inference**: Powered by Groq's high-speed LLaMA 3.1 8B instant model.

### 👨‍🏫 2. Dual Role Dashboards (Students & Teachers)
* **Student Dashboard**:
  * Browse curated channels, playlists, and video lectures.
  * Access downloadable PDF notes and view lecture transcripts.
  * Attempt AI-generated quizzes and track study progress.
  * Built-in Pomodoro/Study Timer with stats.
* **Teacher Dashboard**:
  * Create educational channels & organize playlists.
  * Upload lecture notes (PDFs) and video content.
  * Schedule & host live classes for enrolled students.
  * Monitor content engagement.

### 📝 3. Dynamic AI Quiz Engine
* Generates custom multiple-choice quizzes on specified subjects and difficulty levels.
* Instant grading with detailed explanations for correct and incorrect answers.
* History of quiz attempts and performance analytics.

### 📚 4. Course & Resource Management
* Categorized subjects and topic hierarchies.
* Integrated video player with support for lecture content and embedded media.
* Journal entries & personalized study notes.

---

## 🛠️ Tech Stack & Architecture

| Component | Technology |
| :--- | :--- |
| **Backend Framework** | [Django 6.0+](https://www.djangoproject.com/) (Python) |
| **LLM Provider** | [Groq API](https://groq.com/) (`llama-3.1-8b-instant`) |
| **Vector Database** | [ChromaDB](https://www.trychroma.com/) |
| **Embeddings** | Sentence Transformers / Vector Embeddings |
| **Database** | SQLite3 (Default) / PostgreSQL Compatible |
| **Frontend** | HTML5, Modern CSS (Glassmorphism & Responsive Layout), Vanilla JavaScript |

---

## 🚀 Quick Start Guide

### 1. Prerequisites
* Python 3.10+ installed on your system.
* Git installed.

### 2. Clone the Repository
```bash
git clone https://github.com/subodha007/studyai.git
cd studyai
```

### 3. Set Up Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install django requests chromadb sentence-transformers
```

### 5. Environment Variables Setup
Set your **Groq API Key** as an environment variable (or configure it in `studyai/settings.py`):

```bash
# Windows (PowerShell)
$env:GROQ_API_KEY="your_groq_api_key_here"

# Linux / macOS
export GROQ_API_KEY="your_groq_api_key_here"
```

### 6. Apply Database Migrations
```bash
python manage.py migrate
```

### 7. Create Superuser (Admin)
```bash
python manage.py createsuperuser
```

### 8. Run Development Server
```bash
python manage.py runserver
```

Visit the application at `http://127.0.0.1:8000/` in your browser.

---

## 📁 Project Directory Structure

```
studyai/
│
├── core/                        # Main Application Package
│   ├── migrations/              # Database Migration History
│   ├── services/                # Modular Business & AI Services
│   │   ├── ai_tutor_service.py  # LLM System Prompting & Decision Logic
│   │   ├── embedding_service.py # Text Embedding & Vectorization
│   │   ├── ingestion_service.py # Document Ingestion (PDFs/Notes)
│   │   ├── quiz_service.py      # AI Quiz Generation Logic
│   │   └── rag_service.py       # ChromaDB Context Retrieval
│   ├── static/                  # CSS, JS, and Static Assets
│   ├── templates/core/          # HTML Templates (Auth, Student, Teacher, Quiz, etc.)
│   ├── models.py                # Database Models (Profiles, Quizzes, Notes, Channels)
│   ├── views.py                 # View Handlers & API Controllers
│   └── urls.py                  # App-level Routing
│
├── studyai/                     # Django Project Configuration
│   ├── settings.py              # Application Settings & API Configuration
│   └── urls.py                  # Root URL Routing
│
├── media/                       # Uploaded Notes, Videos & Images
├── chroma_db/                   # ChromaDB Local Vector Storage
├── manage.py                    # Django Management CLI
├── .gitignore                   # Ignored Files & Directories
├── LICENSE                      # Project License
└── README.md                    # Project Documentation
```

---

## 🤝 Contributing

Contributions are welcome! If you'd like to improve features or fix bugs:
1. Fork the project repository.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for more details.
