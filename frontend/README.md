# 🎓 GapFinder AI – AI-Powered Diagnostic Study Assistant

GapFinder AI is an AI-powered learning assistant that helps students identify knowledge gaps, evaluate their understanding, and create personalized revision plans.

## 🚀 Features

- **User Authentication:** Secure student login and registration.
- **Document Upload:** Upload PDF and TXT study materials.
- **AI Study Assistant:** Ask questions and receive AI-generated answers based on uploaded study materials.
- **RAG-Based Retrieval:** Retrieve relevant information from uploaded documents with source references.
- **Diagnostic Quiz:** Generate topic-based MCQ quizzes.
- **Automated Evaluation:** Calculate quiz scores and evaluate student performance.
- **Gap Analysis:** Classify topics as Weak, Medium, or Strong.
- **Revision Planner:** Generate personalized revision schedules.
- **Progress Tracking:** Track quiz attempts and performance.

## 🛠️ Tech Stack

### Frontend
- React.js
- Vite
- Axios
- CSS

### Backend
- Python
- FastAPI
- SQLAlchemy
- SQLite
- ChromaDB
- Google Gemini API
- PyMuPDF

## 📁 Project Structure

```text
diagnostic-study-ai/
│
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── database.py
│   ├── models.py
│   ├── ingestion.py
│   ├── rag_engine.py
│   ├── vector_store.py
│   ├── gemini_service.py
│   ├── quiz_engine.py
│   ├── seed_demo.py
│   └── .env
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── App.css
│   └── package.json
│
├── storage/
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd diagnostic-study-ai
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
```

Activate virtual environment:

Windows:
```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install fastapi uvicorn sqlalchemy python-jose passlib python-multipart chromadb pymupdf google-generativeai python-dotenv
```

Create a `.env` file inside the backend folder and add your Gemini API key and required application settings.

Start backend:

```bash
uvicorn main:app --reload
```

Backend API documentation:

http://127.0.0.1:8000/docs

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm install axios
npm run dev
```

Open the local URL displayed by Vite.

## 🔐 Demo Login

Email: `student@demo.com`

Password: `demo123`

## 🔄 Application Workflow

1. Login as a student.
2. Upload study materials.
3. Ask questions using the AI Study Assistant.
4. Generate a diagnostic quiz.
5. Attempt and submit the quiz.
6. View topic-wise gap analysis.
7. Generate a personalized revision plan.
8. Track performance through the progress dashboard.

## 🎯 Objective

The main objective of GapFinder AI is to make learning more personalized and effective by identifying weak areas and helping students improve through AI-powered assessment and revision.

## 👩‍💻 Developed By

Saloni Sahu