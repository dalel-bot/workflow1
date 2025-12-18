import os
import uvicorn

# Configuration des variables d'environnement
os.environ["PORT"] = "8000"
os.environ["LOGLEVEL"] = "INFO"
os.environ["CODEWORDS_API_KEY"] = "demo_key"
os.environ["CODEWORDS_RUNTIME_URI"] = "http://localhost:8080"

if __name__ == "__main__":
    uvicorn.run("my_riasec_career_advisor:app", host="0.0.0.0", port=8000, reload=True)