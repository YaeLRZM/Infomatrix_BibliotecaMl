from fastapi import FastAPI

app = FastAPI(title="Infomatrix API")

@app.get("/")
def root():
    return {"message": "API Infomatrix funcionando 🚀"}