# 🎓 Smart College Event System

A web-based platform built with **Flask** and **SQLite** designed to centralize college event management. It features automated email notifications, role-based access control, and a background scheduler for event reminders.

---

## ✨ Features

### 🔐 User Management
- **Role-Based Access**: Distinct permissions for **Faculty** (Create, Edit, Delete) and **Students** (View only).
- **Secure Auth**: Password hashing using `werkzeug.security` and session management via `Flask-Login`.
- **Validation**: Real-time frontend validation for registration (Email availability, password strength, etc.).

### 📅 Event Management
- **CRUD Operations**: Faculty can easily manage the lifecycle of college events.
- **Dynamic Dashboard**: Overview of total events, upcoming activities, and real-time countdowns for event dates.
- **Responsive UI**: Built with Bootstrap 5 for a clean look on mobile and desktop.

### 🔔 Automated Notifications
- **Instant Alerts**: Sends an email to all registered users immediately when a new event is created.
- **Smart Reminders**: Integrated `APScheduler` checks every 12 hours and sends reminder emails (1, 3, or 7 days before the event) automatically.

---

## 🛠️ Tech Stack

- **Backend**: Python (Flask)
- **Database**: SQLite3
- **Scheduler**: Advanced Python Scheduler (APScheduler)
- **Styling**: Bootstrap 5, Bootstrap Icons, Google Fonts
- **Email**: SMTP (Gmail)

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.8+
- A Gmail account (for SMTP)

### 2. Installation
Clone the repository:
```bash
git clone [https://github.com/yourusername/college-event-system.git](https://github.com/yourusername/college-event-system.git)
cd college-event-system
