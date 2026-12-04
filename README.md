
# FoodShare – Food Donation & Distribution Management System

## Project Overview
FoodShare is a web-based food donation and distribution management platform. It connects food donors with receivers and helps manage food donations and distribution requests.

## Technologies Used
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: SQLite
- DevOps: Git, Docker, Docker Compose, GitHub Actions

## Main Modules
1. User Registration and Login
2. Donor Dashboard
3. Food Donation Management
4. Receiver Dashboard
5. Food Request Management
6. Admin Dashboard
7. Request Approval and Distribution Tracking

## Project Structure
- app.py – Flask application and backend routes
- templates/ – HTML pages
- static/ – CSS and JavaScript
- database/ – Database schema
- tests/ – Application tests
- Dockerfile – Docker image configuration
- docker-compose.yml – Container configuration
- .github/workflows/ – GitHub Actions CI workflow

## Run Locally
1. Install Python and Flask.
2. Open the project folder in VS Code.
3. Run:

   python app.py

4. Open http://127.0.0.1:5000

## Default Administrator Login
Email: admin@foodshare.com
Password: Admin@123

Change the default password and secret key before deploying publicly.

## Docker
After installing and starting Docker Desktop, run:

docker compose up --build

Open http://localhost:5000

## Testing
Install pytest and run:

python -m pytest

## Continuous Integration
GitHub Actions checks Python syntax and builds the Docker image when code is pushed to the main branch.

## Future Enhancements
- Google OAuth authentication
- Location-based food discovery
- Email notifications
- Food pickup scheduling
- Donation analytics and reports

## Project Purpose
To reduce food waste, encourage food sharing and help surplus food reach people in need.
