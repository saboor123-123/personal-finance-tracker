# Personal Finance Tracker

A full-stack personal finance management app built with **Python Flask** (backend API) and **vanilla JavaScript** (frontend dashboard). Track income, expenses, set budgets, and visualize your spending habits.

![Python](https://img.shields.io/badge/Python-Flask-blue?logo=python)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-yellow?logo=javascript)
![SQLite](https://img.shields.io/badge/SQLite-Database-green?logo=sqlite)

## Features

- Add, view, and delete income/expense transactions
- Interactive dashboard with monthly income vs expense trends
- Spending breakdown by category with visual charts
- Budget tracking with progress bars
- Month-by-month filtering
- CSV import support
- RESTful API with full CRUD operations
- Responsive dark-themed UI

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, Flask, SQLite |
| Frontend | HTML, CSS, JavaScript |
| API | RESTful with JSON |
| Database | SQLite with normalized schema |

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Start the backend API
python backend/app.py

# Open frontend/index.html in your browser
```

The API runs on `http://localhost:5000` and the frontend connects to it automatically.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/categories | List all categories |
| POST | /api/categories | Create a category |
| GET | /api/transactions | List transactions (with filters) |
| POST | /api/transactions | Add a transaction |
| DELETE | /api/transactions/:id | Delete a transaction |
| GET | /api/dashboard | Get dashboard analytics |
| GET | /api/budgets | Get budget status |
| POST | /api/budgets | Set a budget |
| POST | /api/import/csv | Import from CSV |

## Author

**Muhammad Saboor** - [GitHub](https://github.com/saboor123-123)
