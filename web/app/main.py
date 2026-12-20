from fastapi import FastAPI

app = FastAPI(title="Elden Ring Wiki")


@app.get("/healthz")
def healthz():
    return {"ok": True}
