from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Book API Example")

# --- Define Book model ---
class Book(BaseModel):
    id: int
    title: str
    author: str
    pages: int

# --- In-memory data ---
books = [
    Book(id=1, title="My Book My Wish", author="Anirudh", pages=320),
    Book(id=2, title="My Die I will Die", author="Manideep", pages=464),
    Book(id=3, title="My Life My rules", author="Shashank", pages=304)
]

# --- Endpoint 1: List all books ---
@app.get("/books")
def get_books():
    return books

# --- Endpoint 2: Take book input and return details ---
@app.post("/books/details")
def get_book_details(book: Book):
    details = {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "pages": book.pages,
        "category": "Short Read" if book.pages < 350 else "Long Read",
        "reading_time_hours": round(book.pages / 50, 1)  # 50 pages/hour estimate
    }
    return details
@app.get("/")
def home():
    return {"message": "Books API is running", "try": ["/books", "/docs"]}
