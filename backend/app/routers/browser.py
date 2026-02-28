from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from app.services.browser import click_and_scrape, scrape_text, take_screenshot

router = APIRouter(prefix="/browser", tags=["browser"])


class ScrapeRequest(BaseModel):
    url: str


class ClickRequest(BaseModel):
    url: str
    selector: str


@router.post("/screenshot")
async def screenshot(request: ScrapeRequest):
    try:
        image = await take_screenshot(request.url)
        return Response(content=image, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scrape")
async def scrape(request: ScrapeRequest):
    try:
        return await scrape_text(request.url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/click-and-scrape")
async def click(request: ClickRequest):
    try:
        return await click_and_scrape(request.url, request.selector)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
