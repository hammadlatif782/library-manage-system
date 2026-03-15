# ===== Library Management System =====
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from abc import ABC, abstractmethod
from datetime import date


# ---------- Policy (Abstraction) ----------
class FinePolicy(ABC):
    @abstractmethod
    def calculate(self, days_late: int) -> float:
        ...


class SimpleFinePolicy(FinePolicy):
    def __init__(self, per_day: float = 5.0):
        self.per_day = per_day

    def calculate(self, days_late: int) -> float:
        return max(0, days_late * self.per_day)


# ---------- Data Models ----------
@dataclass
class Book:
    book_id: str
    title: str
    author: str
    __available: bool = field(default=True, repr=False)

    def borrow(self) -> None:
        if not self.__available:
            raise ValueError(f"Book '{self.title}' is not available.")
        self.__available = False

    def return_book(self) -> None:
        self.__available = True

    def is_available(self) -> bool:
        return self.__available


@dataclass
class Member:
    member_id: str
    name: str
    __borrowed_books: Set[str] = field(default_factory=set, repr=False)

    def borrow_book(self, book_id: str, limit: int = 3) -> None:
        if len(self.__borrowed_books) >= limit:
            raise ValueError(f"Member '{self.name}' reached borrow limit ({limit})")
        self.__borrowed_books.add(book_id)

    def return_book(self, book_id: str) -> None:
        if book_id not in self.__borrowed_books:
            raise ValueError(f"Member '{self.name}' did not borrow book '{book_id}'")
        self.__borrowed_books.remove(book_id)

    @property
    def borrowed_books(self) -> Set[str]:
        return set(self.__borrowed_books)


@dataclass
class BorrowRecord:
    member_id: str
    book_id: str
    borrow_date: date
    return_date: Optional[date] = None


# ---------- Main Business Class ----------
class Library:
    def __init__(self, fine_policy: FinePolicy):
        self.fine_policy = fine_policy
        self.books: Dict[str, Book] = {}
        self.members: Dict[str, Member] = {}
        self.records: List[BorrowRecord] = []

    def add_book(self, book_id: str, title: str, author: str) -> None:
        if book_id in self.books:
            raise ValueError(f"Book ID '{book_id}' already exists.")
        self.books[book_id] = Book(book_id, title, author)

    def add_member(self, member_id: str, name: str) -> None:
        if member_id in self.members:
            raise ValueError(f"Member ID '{member_id}' already exists.")
        self.members[member_id] = Member(member_id, name)

    def borrow_book(self, member_id: str, book_id: str, borrow_date: date) -> None:
        # 1) validate IDs exist
        if member_id not in self.members:
            raise ValueError(f"Member ID '{member_id}' does not exist.")
        if book_id not in self.books:
            raise ValueError(f"Book ID '{book_id}' does not exist.")

        member = self.members[member_id]
        book = self.books[book_id]

        # 2) book.borrow()
        book.borrow()

        # 3) member.borrow_book(book_id)
        member.borrow_book(book_id)

        # 4) append BorrowRecord
        self.records.append(BorrowRecord(member_id, book_id, borrow_date))

    def return_book(self, member_id: str, book_id: str, return_date: date) -> float:
        # 1) validate IDs exist
        if member_id not in self.members:
            raise ValueError(f"Member ID '{member_id}' does not exist.")
        if book_id not in self.books:
            raise ValueError(f"Book ID '{book_id}' does not exist.")

        member = self.members[member_id]
        book = self.books[book_id]

        # 2) member.return_book(book_id)
        member.return_book(book_id)

        # 3) book.return_book()
        book.return_book()

        # 4) find open record and close it
        record = next(
            (r for r in self.records if r.member_id == member_id
             and r.book_id == book_id and r.return_date is None),
            None
        )
        if record is None:
            raise ValueError("No active borrow record found for this book and member.")

        record.return_date = return_date

        # 5) compute fine using policy
        days_borrowed = (return_date - record.borrow_date).days
        allowed_days = 7  # 7-day borrow period
        days_late = max(0, days_borrowed - allowed_days)
        fine = self.fine_policy.calculate(days_late)
        return fine


# ---------- Example Usage ----------
if __name__ == "__main__":
    library = Library(fine_policy=SimpleFinePolicy(per_day=10.0))
    
    # Add members and books
    library.add_member("M001", "Ali")
    library.add_book("B001", "Python Basics", "Author A")
    
    # Borrow book
    borrow_date = date(2026, 3, 10)
    library.borrow_book("M001", "B001", borrow_date)
    print("Book borrowed successfully.")
    
    # Return book
    return_date = date(2026, 3, 20)
    fine = library.return_book("M001", "B001", return_date)
    print(f"Book returned. Fine: {fine}")