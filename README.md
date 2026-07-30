# Student Management System

A Django-based Student Management System for managing students, teachers, courses, attendance, examinations, and academic records.

## Features

- User login and authentication
- Student management
- Teacher management
- Course management
- Student enrollment
- Attendance management
- Examination and marks management
- Dashboard for managing records
- Django Admin Panel

## Setup

Create and activate a virtual environment.

Install dependencies:

```bash
pip install -r requirements.txt
```

Apply migrations:

```bash
python manage.py migrate
```

Run the development server:

```bash
python manage.py runserver
```

Open your browser and visit:

```
http://127.0.0.1:8000/
```

## Notes

- The project uses SQLite as the default database.
- Static files and uploaded media are stored in the local project folders.
- Administrative tasks can be performed through the Django Admin interface.
