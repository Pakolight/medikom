# Medikom Clinic Communication System

## Overview

The Medikom Clinic Communication System is an internal platform designed to facilitate communication between patients and operators at a clinic. This system integrates a Telegram bot for direct messaging, along with a robust backend using Django and Django REST API to manage database interactions and client-server communications.

## Key Features

- **Telegram Bot Integration**: Allows real-time communication between patients and clinic operators via Telegram.
- **Admin Panel**: A Django-powered interface for managing patient data, appointments, and operator accounts.
- **Dynamic Operator Management**: Ability to scale the number of operators through account creation within the admin panel.
- **Statistical Dashboard**: Provides statistics about bot interactions, built using Django REST API and served to a React frontend.

## Technologies Used

- **PyTelegramBot**: For handling communications with the Telegram API.
- **Django**: Serves as the backbone for database operations (using Django ORM) and admin panel functionalities.
- **Django REST API**: Facilitates client-side communications for the React frontend to display Telegram bot statistics.
- **Redis**: Used for temporary data storage and caching.
- **PostgreSQL**: The primary database for storing persistent data.
- **React**: Used for developing the frontend for statistical dashboards.

## Getting Started

### Prerequisites

- Python 3.10+
- Django 3.2+
- PostgreSQL
- Redis server

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/MedikomHub/Medikom-app.git
   cd Medikom-app
   
2. **Set up a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
3. **Install the requirements:**
   ```bash
   pip install -r requirements.txt 
4. **Set up the database:**
   ```bash
    # Make sure PostgreSQL is running
    # Configure the database settings in settings.py
    python manage.py migrate
5. **Start the development server:**
    ```bush
    python manage.py runserver
6. **Configure and start the Redis server:**'
    ```bush
    # Ensure Redis is installed and running
    redis-server

## Usage
- To interact with the Telegram bot, start a chat with the configured bot on Telegram.
Access the admin panel by navigating to http://localhost:8000/admin in your web browser.

#### Data Migration for Testing or Statistical Purposes

To facilitate testing or to perform statistical analyses, you can migrate data from a previous bot system or another database by using the provided scripts:

- **Copying User Data**: Run `save_data_from_list_user.py` to copy all visitor data from the Telegram bot along with any user-provided information. This script ensures that all relevant data about bot interactions and user responses are transferred to your testing or analytics environment.

- **Saving Data by Incident Type**: Use `save_data_by_type.py` to categorize and save data based on the type of inquiry, such as emergency assistance, operations, or appointment bookings. This script helps in organizing data for more targeted analysis or reporting needs.

To execute these scripts, navigate to your project directory and run:
   ```bash
   python save_data_from_list_user.py
   python save_data_by_type.py
```
## Contact
   For more information, contact us at botmedikom@gmail.com.