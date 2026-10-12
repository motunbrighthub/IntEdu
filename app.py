import torch
import json
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM
from contextlib import asynccontextmanager
import os
from sqlalchemy.orm import Session
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

# Database file configuration tracking
import model 

MODEL_ID = "NCAIR1/N-ATLaS"
HF_TOKEN = os.getenv("HF_TOKEN", "your_token_here")
model_dict = {}

# Single Unified Lifespan configuration handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading N-ATLAS into memory...")
    try:
        model_dict["tokenizer"] = AutoTokenizer.from_pretrained(MODEL_ID, token=HF_TOKEN)
        model_dict["model"] = AutoModelForCausalLM.from_pretrained(
            MODEL_ID, 
            token=HF_TOKEN,
            dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto"
        )
        print("Model loaded successfully!")
    except Exception as e:
        print(f"Error loading N-ATLAS weights: {e}")
    yield
    model_dict.clear()

app = FastAPI(title="IntEdu Core System", lifespan=lifespan)

# Allow Cross-Origin Resource Sharing for easy local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database Dependency injection loop
def get_db():
    db = model.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Structured Pydantic Schemas
class TutorChatRequest(BaseModel):
    student_id: str
    subject: str
    user_message: str

class AnalyticsRequest(BaseModel):
    student_id: str
    subject: str

# Local prediction generation helper
def query_natlas(prompt: str, max_tokens=300, temp=0.5):
    tokenizer = model_dict.get("tokenizer")
    target_model = model_dict.get("model")
    
    if not tokenizer or not target_model:
        raise HTTPException(status_code=503, detail="Model is still caching or loading into VRAM.")
        
    inputs = tokenizer(prompt, return_tensors="pt").to(target_model.device)
    with torch.no_grad():
        outputs = target_model.generate(
            **inputs, max_new_tokens=max_tokens, 
            do_sample=True, temperature=temp, top_p=0.9
        )
    return tokenizer.decode(outputs, skip_special_tokens=True)

# ----------------- 1. AI TUTOR ENDPOINT -----------------
@app.post("/api/tutor")
def ai_tutor(payload: TutorChatRequest, db: Session = Depends(get_db)):
    past_chats = db.query(model.ChatHistory).filter(model.ChatHistory.student_id == payload.student_id).all()
    
    system_instruction = (
        f"You are IntEdu-AI, a friendly, encouraging, expert school tutor specializing in {payload.subject}. "
        "Your job is to explain complex academic topics simply. You use local Nigerian cultural examples "
        "and analogies (like comparing marketplace trade to economics, or local transport to physics) to help students learn. "
        "Speak primary English mixed naturally with Nigerian-accented English, Hausa, Igbo, or Yoruba depending on the student's tone. "
        "Do not answer the whole question instantly; ask guided questions to test their understanding.\n"
    )
    
    full_context = system_instruction
    for chat in past_chats:
        full_context += f"{chat.role.capitalize()}: {chat.content}\n"
    full_context += f"User: {payload.user_message}\nAssistant:"

    ai_response = query_natlas(full_context, max_tokens=256, temp=0.6)
    
    db.add(model.ChatHistory(student_id=payload.student_id, role="user", content=payload.user_message))
    db.add(model.ChatHistory(student_id=payload.student_id, role="assistant", content=ai_response))
    db.commit()
    
    return {"reply": ai_response}

# ----------------- 2. ANALYTICS PERFORMANCE ENDPOINT -----------------
@app.post("/api/analytics/evaluate")
def evaluate_performance(payload: AnalyticsRequest, db: Session = Depends(get_db)):
    chats = db.query(model.ChatHistory).filter(model.ChatHistory.student_id == payload.student_id).all()
    if not chats:
        raise HTTPException(status_code=404, detail="No student history found to evaluate.")
    
    transcript = "\n".join([f"{c.role}: {c.content}" for c in chats])
    
    analysis_prompt = (
        "Review the following student tutoring log transcript. Output your evaluation STRICTLY in valid raw JSON format "
        "containing these keys: 'understanding_score' (integer 1 to 10 based on how well they grasp the topic), "
        "'engagement_level' ('High', 'Medium', or 'Low'), 'mistakes_made' (briefly listed), and 'feedback' (one constructive sentence to help them improve).\n\n"
        f"Transcript:\n{transcript}\n\nJSON Evaluation:"
    )
    
    raw_analysis = query_natlas(analysis_prompt, max_tokens=200, temp=0.1)
    
    try:
        metrics = json.loads(raw_analysis)
        
        perf_entry = model.PerformanceMetric(
            student_id=payload.student_id,
            subject=payload.subject,
            understanding_score=float(metrics.get("understanding_score", 5)),
            engagement_level=metrics.get("engagement_level", "Medium"),
            mistakes_made=str(metrics.get("mistakes_made", "")),
            feedback=metrics.get("feedback", "")
        )
        db.add(perf_entry)
        db.commit()
        return metrics
    except Exception as e:
        return {"error": "Failed parsing automated metrics", "raw_output": raw_analysis}

# Serve Frontend HTML
@app.get("/", response_class=HTMLResponse)
def read_root():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "<h1>Welcome to IntEdu Core API</h1><p>Frontend index.html file not found in directory.</p>"
