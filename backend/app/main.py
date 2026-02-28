from fastapi import FastAPI

from app.routers import browser

app = FastAPI()

app.include_router(browser.router)


@app.get("/")
def root():
    return {"message": "Hello World"}
