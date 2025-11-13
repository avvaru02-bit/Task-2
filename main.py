# main.py
from typing import List
from fastapi import FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import logging

# ---------- app & logger ----------
app = FastAPI(title="Book API Example")
logger = logging.getLogger("books")
logging.basicConfig(level=logging.INFO)

# ---------- models ----------
class Book(BaseModel):
    id: int
    title: str
    author: str
    pages: int = Field(..., gt=0, description="Total number of pages (>0)")

class BookDetails(BaseModel):
    id: int
    title: str
    author: str
    pages: int
    category: str
    reading_time_hours: float

class ErrorResponse(BaseModel):
    detail: str

# ---------- mock data / repo ----------
BOOKS: List[Book] = [
    Book(id=1, title="My Book My Wish", author="Anirudh", pages=320),
    Book(id=2, title="My Die I will Die", author="Manideep", pages=464),
    Book(id=3, title="My Life My rules", author="Shashank", pages=304),
]

# ---------- service layer ----------
class BookService:
    @staticmethod
    def list_books() -> List[Book]:
        # Service could do DB calls, etc. Here we just return in-memory list
        return BOOKS

    @staticmethod
    def build_details(book: Book) -> BookDetails:
        category = "Short Read" if book.pages < 350 else "Long Read"
        reading_time = round(book.pages / 50, 1)  # 50 pages/hour estimate
        return BookDetails(
            id=book.id,
            title=book.title,
            author=book.author,
            pages=book.pages,
            category=category,
            reading_time_hours=reading_time,
        )

svc = BookService()

# ---------- global 422 handler (optional; nicer message) ----------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_req, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Invalid request body or types", "errors": exc.errors()},
    )

# ---------- controllers with pre-service validation & try/except ----------

@app.get(
    "/books",
    response_model=List[Book],
    responses={500: {"model": ErrorResponse}},
)
def get_books():
    try:
        data = svc.list_books()
        if not data:  # business rule: empty list not allowed (optional)
            raise HTTPException(status_code=404, detail="No books found")
        return data
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to fetch books")
        raise HTTPException(
            status_code=500, detail="Unexpected error while fetching books"
        ) from e


@app.post(
    "/books/details",
    response_model=BookDetails,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def get_book_details(book: Book):
    # ---- controller-side validations BEFORE calling the service ----
    try:
        # basic content checks beyond Pydantic's type validation
        if not str(book.title).strip():
            raise HTTPException(status_code=400, detail="Title cannot be empty")
        if not str(book.author).strip():
            raise HTTPException(status_code=400, detail="Author cannot be empty")
        if book.pages <= 0 or book.pages > 10_000:
            raise HTTPException(
                status_code=400, detail="Pages must be between 1 and 10000"
            )
        if book.id <= 0:
            raise HTTPException(status_code=400, detail="Id must be a positive integer")

        # optional rule: ensure the book exists in our list by id/title (example)
        found = next((b for b in BOOKS if b.id == book.id), None)
        if not found:
            # you can relax this if details are allowed for any arbitrary book
            raise HTTPException(status_code=404, detail=f"Book id={book.id} not found")

        # ---- call service AFTER validations pass ----
        return svc.build_details(book)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to build book details")
        raise HTTPException(
            status_code=500, detail="Unexpected error while building details"
        ) from e


@app.get("/")
def home():
    return {"message": "Books API is running", "try": ["/books", "/docs"]}
