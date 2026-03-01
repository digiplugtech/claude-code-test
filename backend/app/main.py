from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_db
from app.routers import browser, trading
from app.routers import catalog


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(browser.router)
app.include_router(trading.router)
app.include_router(catalog.router)


@app.get("/")
def root():
    return {"message": "Hello World"}
