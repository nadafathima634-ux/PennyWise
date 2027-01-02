# PennyWise – Personal Expense Tracker

**PennyWise** is a web-based personal expense tracking application developed to help users organize and manage their finances. It provides a simple interface for recording income and expenses, managing budgets, and tracking savings goals.

## Features

- **User Authentication:** User registration, login and logout.
- **Dashboard:** An overview of financial activities.
- **Transaction Management:** Add, view, edit and delete income and expense transactions.
- **Category Management:** Organize transactions using expense and income categories.
- **Budget Management:** Set and monitor monthly budgets.
- **Savings Goals:** Create and track savings goals.
- **Multiple User Accounts:** Individual user accounts for managing personal financial records.

## Screenshots

### Login
![Login](screenshots/login.png)

### Dashboard
![Dashboard](screenshots/dashboard-overview.png)

![Dashboard Analytics](screenshots/dashboard-analytics.png)
![Dashboard summery](screenshots/dashboard-summery.png)

### Transactions

![Transaction Form](screenshots/transaction-form.png)
![Transaction History](screenshots/transaction-history.png)

### Categories
![Categories](screenshots/categories.png)

### Budget Management
![Budget Planning](screenshots/budget-plan.png)

![Budget Overview](screenshots/budget-overview.png)

### Savings Goals
![Savings Goals](screenshots/savings-goals-creation.png)

![Savings Goals](screenshots/savings-goals-overview.png)

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML | Web page structure |
| CSS | Styling and layout |
| JavaScript | Frontend interactivity |
| Jinja2 | HTML templating |

## Project Structure

```text
PersonalExpenseTracker/
│
├── app.py
├── database.py
├── schema.sql
├── init_db.py
├── requirements.txt
├── .env
│
├── routes/
│   ├── auth.py
│   ├── dashboard.py
│   ├── transactions.py
│   └── planning.py
│
├── static/
│   └── css/
│       └── style.css
│
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── transactions.html
    ├── categories.html
    ├── budgets.html
    └── goals.html
```

## Installation and Setup

Follow these steps to run PennyWise locally.

### 1. Clone the repository

```bash
git clone https://github.com/nadafathima634-ux/PennyWise.git
```

### 2. Navigate to the project directory

```bash
cd PennyWise
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install the required packages

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file in the project root directory and add your own secret key:

```env
SECRET_KEY=your-secret-key
```

Do not share or upload your actual `.env` file.

### 7. Initialize the database

```bash
python init_db.py
```

### 8. Run the application

```bash
python app.py
```

Open the local address displayed in your terminal in your web browser.

## Project Status

Developed as an academic project. The application is intended to run locally and may be extended with additional features in the future.

## Author

**Nada Fathima**