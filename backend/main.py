import uuid
from pathlib import Path
import json


from fastapi import (
    FastAPI, Depends, HTTPException,
    UploadFile, File, Form
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database import get_db, create_tables
from models import User, Document, Quiz, LoginRequest, RegisterRequest
from pydantic import BaseModel
from rag_engine import retrieve_context
from gemini_service import generate_answer


from auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)

from ingestion import process_document
from vector_store import add_document_chunks
from quiz_engine import generate_quiz


app = FastAPI(
    title="GapFinder AI",
    description="AI-Powered Diagnostic Study Assistant",
    version="1.0.0"
)


# Frontend connection

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://gap-finder-ai-gray-two.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


security = HTTPBearer()

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
def startup():
    create_tables()


@app.get("/")
def home():
    return {
        "message": "Welcome to GapFinder AI API",
        "status": "running"
    }


# ---------------- AUTHENTICATION ----------------

@app.post("/auth/register")
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):

    if len(data.password) < 6:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 6 characters"
        )

    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "Registration successful",
        "user_id": user.id
    }


@app.post("/auth/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user or not verify_password(
        data.password,
        user.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


@app.get("/auth/me")
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    payload = decode_access_token(credentials.credentials)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.id == int(payload["sub"])
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email
    }


# ---------------- DOCUMENT UPLOAD ----------------

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    allowed_types = [
        "syllabus",
        "study_material",
        "past_paper"
    ]

    if doc_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid document category"
        )

    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are allowed"
        )

    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    file_path = UPLOAD_DIR / unique_name

    try:
        with open(file_path, "wb") as buffer:
            while True:
                content = await file.read(1024 * 1024)

                if not content:
                    break

                buffer.write(content)

        result = process_document(file_path)

        if not result["chunks"]:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in document"
            )

        document = Document(
            user_id=current_user["id"],
            filename=original_name,
            file_path=str(file_path),
            doc_type=doc_type,
            total_pages=result["total_pages"],
            total_chunks=result["total_chunks"],
            extracted_content="\n".join(
                chunk["text"] for chunk in result["chunks"]
            )
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        # Store document chunks in ChromaDB
        stored_chunks = add_document_chunks(
        user_id=current_user["id"],
        document_id=document.id,
        filename=original_name,
        doc_type=doc_type,
        chunks=result["chunks"]
        )

        return {
            "message": "Document uploaded successfully!",
            "document_id": document.id,
            "filename": document.filename,
            "category": document.doc_type,
            "total_pages": document.total_pages,
            "total_chunks": document.total_chunks,
            "stored_chunks":stored_chunks
        }

    except HTTPException:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    except Exception as error:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

    finally:
        await file.close()

@app.get("/documents")
def get_documents(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    documents = db.query(Document).filter(
        Document.user_id == current_user["id"]
    ).all()

    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "doc_type": doc.doc_type,
            "total_pages": doc.total_pages,
            "total_chunks": doc.total_chunks
        }
        for doc in documents
    ]

class SearchRequest(BaseModel):
    question: str

@app.post("/documents/search")
def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    results = retrieve_context(
        user_id=current_user["id"],
        question=request.question,
        n_results=3
    )

    if not results:
        return {
            "message": "No relevant information found.",
            "results": []
        }

    return {
        "question": request.question,
        "results": results
    }

class AIAskRequest(BaseModel):
    question: str


@app.post("/ai/ask")
def ask_ai(
    request: AIAskRequest,
    current_user: dict = Depends(get_current_user)
):
    # Step 1: Search relevant content in ChromaDB
    results = retrieve_context(
        user_id=current_user["id"],
        question=request.question,
        n_results=3
    )

    # Step 2: Check whether relevant content exists
    if not results:
        return {
            "answer": "Sorry, your uploaded study material does not contain sufficient information to answer this question.",
            "sources": []
        }

    # Step 3: Prepare context for Gemini
    context = "\n\n".join(
        [
            f"Source: {item['filename']}, Page: {item['page']}\n{item['text']}"
            for item in results
        ]
    )

    # Step 4: Generate AI answer
    answer = generate_answer(
        question=request.question,
        context=context
    )

    # Step 5: Return answer with sources
    sources = [
        {
            "filename": item["filename"],
            "page": item["page"],
            "doc_type": item["doc_type"]
        }
        for item in results
    ]

    return {
        "question": request.question,
        "answer": answer,
        "sources": sources
    }
class QuizGenerateRequest(BaseModel):
    number_of_questions: int = 5

@app.post("/quiz/generate")
def create_quiz(
    request: QuizGenerateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if request.number_of_questions < 1 or request.number_of_questions > 10:
        raise HTTPException(status_code=400, detail="Question count must be between 1 and 10")

    results = retrieve_context(
        user_id=current_user["id"],
        question="Important concepts, definitions and topics from uploaded study material",
        n_results=10
    )

    if not results:
        raise HTTPException(status_code=404, detail="Please upload study material first.")

    context = "\n\n".join([
        f"Source: {item['filename']}, Page: {item['page']}\n{item['text']}"
        for item in results
    ])

    questions = generate_quiz(
        context=context,
        number_of_questions=request.number_of_questions
    )

    questions = questions[:request.number_of_questions]

    quiz = Quiz(
        user_id=current_user["id"],
        questions_json=json.dumps(questions)
    )

    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    student_questions = []

    for index, question in enumerate(questions):
        student_questions.append({
            "id": index + 1,
            "question": question["question"],
            "options": question["options"],
            "topic": question.get("topic", "General")
        })

    return {
        "message": "Quiz generated successfully",
        "quiz_id": quiz.id,
        "total_questions": len(student_questions),
        "questions": student_questions
    }

class QuizSubmitRequest(BaseModel):
    quiz_id: int
    answers: dict


@app.post("/quiz/submit")
def submit_quiz(
    request: QuizSubmitRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    quiz = db.query(Quiz).filter(
        Quiz.id == request.quiz_id,
        Quiz.user_id == current_user["id"]
    ).first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    questions = json.loads(quiz.questions_json)

    score = 0
    topic_results = {}
    explanations = []

    for index, question in enumerate(questions):
        question_id = str(index + 1)
        correct = question["correct_answer"].upper()
        submitted = str(request.answers.get(question_id, "")).upper()

        is_correct = submitted == correct

        if is_correct:
            score += 1

        topic = question.get("topic", "General")

        if topic not in topic_results:
            topic_results[topic] = {"correct": 0, "total": 0}

        topic_results[topic]["total"] += 1

        if is_correct:
            topic_results[topic]["correct"] += 1

        explanations.append({
            "question": question["question"],
            "your_answer": submitted or "Not attempted",
            "correct_answer": correct,
            "is_correct": is_correct,
            "explanation": question.get("explanation", "")
        })

    total = len(questions)
    percentage = round(score / total * 100) if total else 0

    gap_analysis = []

    for topic, data in topic_results.items():
        accuracy = round(data["correct"] / data["total"] * 100)

        if accuracy >= 80:
            status = "Strong"
        elif accuracy >= 50:
            status = "Medium"
        else:
            status = "Weak"

        gap_analysis.append({
            "topic": topic,
            "accuracy": accuracy,
            "status": status
        })

    quiz.score = score
    quiz.total_questions = total
    quiz.percentage = percentage
    quiz.result_json = json.dumps(gap_analysis)

    db.commit()

    return {
        "message": "Quiz evaluated successfully",
        "score": score,
        "total_questions": total,
        "percentage": percentage,
        "gap_analysis": gap_analysis,
        "explanations": explanations
    }

class RevisionPlanRequest(BaseModel):
    days_left: int = 7
    hours_per_day: float = 2


@app.post("/revision/plan")
def generate_revision_plan(
    request: RevisionPlanRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if request.days_left < 1 or request.hours_per_day <= 0:
        raise HTTPException(
            status_code=400,
            detail="Days and study hours must be greater than zero"
        )

    quiz = db.query(Quiz).filter(
        Quiz.user_id == current_user["id"],
        Quiz.result_json.isnot(None)
    ).order_by(Quiz.id.desc()).first()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Please complete a quiz first."
        )

    topics = json.loads(quiz.result_json)

    # Weak topics first, then Medium, then Strong
    priority = {"Weak": 0, "Medium": 1, "Strong": 2}
    topics.sort(key=lambda x: priority.get(x["status"], 3))

    daily_plan = []

    for day in range(1, request.days_left + 1):
        topic = topics[(day - 1) % len(topics)]

        if topic["status"] == "Weak":
            activity = "Revise concepts, study examples and solve practice questions"
        elif topic["status"] == "Medium":
            activity = "Revise important concepts and practice questions"
        else:
            activity = "Quick revision and mock test practice"

        daily_plan.append({
            "day": day,
            "topic": topic["topic"],
            "current_accuracy": topic["accuracy"],
            "priority": topic["status"],
            "study_hours": request.hours_per_day,
            "activity": activity
        })

    return {
        "message": "Revision plan generated successfully",
        "days": request.days_left,
        "hours_per_day": request.hours_per_day,
        "revision_plan": daily_plan
    }

@app.get("/progress")
def get_progress(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    quizzes = db.query(Quiz).filter(
        Quiz.user_id == current_user["id"]
    ).order_by(Quiz.id.asc()).all()

    return {
        "total_quizzes": len(quizzes),
        "attempts": [
            {
                "quiz_id": q.id,
                "score": q.score,
                "total_questions": q.total_questions,
                "percentage": q.percentage,
                "created_at": q.created_at.isoformat() if q.created_at else None
            }
            for q in quizzes
        ],
        "latest_percentage": quizzes[-1].percentage
            if quizzes and quizzes[-1].percentage is not None else None
    }