import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM
from contextlib import asynccontextmanager
import os

MODEL_ID = "NCAIR1/N-ATLaS"
# Secure approach: Read your token from environment variables
HF_TOKEN = os.getenv("HF_TOKEN", "YOUR_FALLBACK_TOKEN_IF_NEEDED")

# Global variables to store model and tokenizer
model_dict = {}

# 1. Modern Lifespan Event Handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading N-ATLAS model into memory...")
    try:
        model_dict["tokenizer"] = AutoTokenizer.from_pretrained(MODEL_ID, token=HF_TOKEN)
        model_dict["model"] = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            token=HF_TOKEN,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto"
        )
        print("Model loaded successfully!")
    except Exception as e:
        print(f"Error loading model: {e}")
    
    yield  # API is running here
    
    # Clean up operations go here during shutdown
    model_dict.clear()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

# 2. Initialize FastAPI with lifespan
app = FastAPI(title="N-ATLAS API Wrapper", lifespan=lifespan)

class GenerateRequest(BaseModel):
    prompt: str
    max_tokens: int = 256
    temperature: float = 0.7

@app.post("/v1/generate")
def generate(payload: GenerateRequest):
    tokenizer = model_dict.get("tokenizer")
    model = model_dict.get("model")
    
    if not model or not tokenizer:
        raise HTTPException(status_code=503, detail="Model not initialized yet.")
    
    try:
        inputs = tokenizer(payload.prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=payload.max_tokens,
                do_sample=True,
                temperature=payload.temperature,
                top_p=0.9
            )
        response_text = tokenizer.decode(outputs, skip_special_tokens=True)
        return {"response": response_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
