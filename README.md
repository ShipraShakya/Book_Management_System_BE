# Library Book Management (Django, no DB for users)

Minimal Django app that exposes endpoints for a small library system with two user types (admin, regular). Users are in-memory; books are stored in CSV files under `data/`.

Quick start

1. Create a virtualenv and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate    # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Run the Django development server:

```bash
python manage.py runserver 8000
```

Endpoints

- `POST /login` — body JSON: `{ "username": "alice", "password": "alicepass" }`. Returns JWT token and role.
- `GET /home` — requires `Authorization: Bearer <token>` header. Regular users see `data/regularUser.csv`. Admin users see both regular and admin CSVs.
- `POST /addBook` — admin only. Body JSON: `{ "book_name": "Name", "author": "Author", "year": 2020 }`.
- `DELETE /deleteBook` — admin only. Body JSON: `{ "book_name": "Name" }`.

Sample users (in `books/users.py`): `alice` (regular), `charlie` (regular), `bob` (admin). Passwords are `alicepass`, `charliepass`, `bobpass`.

CSV files

- `data/regularUser.csv` — regular user visible books
- `data/adminUser.csv` — admin-only books

Example curl usage

```bash
# login
curl -X POST http://127.0.0.1:8000/login -H "Content-Type: application/json" -d '{"username":"bob","password":"bobpass"}'

# use token
curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/home

# add book (admin)
curl -X POST http://127.0.0.1:8000/addBook -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d '{"book_name":"New Book","author":"Author","year":2021}'

# delete book (admin)
curl -X DELETE http://127.0.0.1:8000/deleteBook -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d '{"book_name":"New Book"}'
```

Notes

- This project keeps users in memory (see `books/users.py`) and uses CSV files for book persistence.
- JWT settings are in `library_project/settings.py`.
