from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from main import graph
import uvicorn

app = FastAPI(title="AI Compiler API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    prompt: str

@app.post("/api/generate")
async def generate_app(req: GenerateRequest):
    try:
        result = graph.invoke({
            "user_input": req.prompt,
            "intent": {},
            "design": {},
            "schema": {},
            "validated": False,
            "errors": ""
        })
        
        return {
            "success": result.get("validated", False),
            "intent": result.get("intent", {}),
            "design": result.get("design", {}),
            "schema": result.get("schema", {}),
            "errors": result.get("errors", "")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
