# PlaceMate – Smart Placement Tracker

**PlaceMate** is a Python-based placement management application designed to help students organize and track their placement journey in one place.

It provides a centralized dashboard to manage job applications, monitor interview progress, track deadlines, organize preparation activities, and analyze placement statistics.

## Features

### 1. Dashboard
- Overview of placement activities.
- Quick summary of applications and progress.

### 2. My Applications
- Add, update, and delete job applications.
- Search and filter application records.
- Export application data to CSV.

### 3. Interview Tracker
- Track interviews linked to job applications.
- Manage multiple interview rounds.
- Monitor interview progress.

### 4. Deadlines & Reminders
- Keep track of important placement deadlines.
- Manage reminders linked to applications.

### 5. Analytics Dashboard
- Visualize placement activity and progress.
- Interactive charts using Plotly.

### 6. Preparation Tracker
- Organize preparation topics and categories.
- Track preparation progress.

### 7. Notes & Preparation
- Maintain multiple preparation notes for companies.
- Organize useful information in one place.

## Application Preview

![PlaceMate Dashboard](assets/screenshots/dashboard.png)

### Additional Feature
- Undo Delete functionality to restore recently deleted records.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web application interface |
| SQLite | Database management |
| Pandas | Data processing |
| Plotly | Interactive data visualization |

## Project Structure

```text
PlaceMate/
│
├── app.py
├── database/
│   └── db.py
│
├── modules/
├── utils/
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation & Setup

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd PlaceMate
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## Database

PlaceMate uses SQLite for local data storage.

The database is initialized by the application. Database files containing personal information are excluded from this repository through `.gitignore`.

## Future Improvements

- Placement analytics and insights.
- Enhanced dashboard customization.
- Cloud database integration.
- User authentication.
- Deployment for wider accessibility.

## Project Goal

The goal of PlaceMate is to simplify placement preparation by bringing application management, interview tracking, preparation planning, and progress analysis together in a single application.