# Financial Dashboard for the Rentals Platform

## Overview
A comprehensive financial dashboard built with Django and PostgreSQL for analyzing short-term rental (STR) property performance. The application provides real-time analytics, revenue tracking, maintenance impact analysis, and guest review insights through an interactive web interface and RESTful API.

## Technology Stack
- **Backend Framework**: Django 5.2.6 with Django REST Framework
- **Database**: PostgreSQL 15 with optimized queries
- **Frontend**: HTML5, CSS3, JavaScript with Chart.js for data visualization
- **Code Quality**: Pre-commit hooks with Black (code formatting), isort, flake8 (linting), and other standard checks
- **Containerization**: Docker Compose for easy deployment
- **Data Processing**: NumPy for statistical calculations
- **Date Handling**: python-dateutil for robust date parsing

## Key Features
- **Revenue Analytics**: Time-series revenue tracking with multiple allocation methods (check-in, check-out, nightly prorating)
- **Property Performance**: Revenue comparison across properties with stay counts
- **Maintenance Impact Analysis**: Lost income calculation due to maintenance blocks
- **Review Analytics**: Monthly average ratings and review count trends
- **Lead Time Analysis**: Booking lead time statistics with histogram visualization
- **Interactive Dashboard**: Real-time filtering by date range and property selection
- **RESTful API**: Complete API for data integration and custom frontend development

## Setup Instructions

### Prerequisites
- Docker and Docker Compose
- Git

### Quick Start
```bash
git clone <repository-url>
cd corzly-project

# For ease of use, you can simply copy the sample env for initializing environment variables
cp .envs/.env.example .envs/.env.local

# Initialize docker containers
docker-compose up -d --build

# Generate static files for our django app
docker compose exec web python manage.py collectstatic

# Load dummy data to our PostgreSQL db using the management project
docker compose exec web python manage.py load_json_data --json_path=/app/data/str_dummy_data_with_booking_date.json

```

## API Endpoints

### Revenue Analytics
- `GET /api/revenue/` - Revenue time-series and property breakdown
  - Query params: `start`, `end`, `properties`, `allocation`
  - Example: `/api/revenue/?start=2023-01-01&end=2023-12-31&properties=1,2,3&allocation=nightly`

### Maintenance Analysis
- `GET /api/maintenance/` - Lost income due to maintenance blocks
  - Query params: `start`, `end`, `properties`
  - Example: `/api/maintenance/?start=2023-01-01&end=2023-12-31&properties=all`

### Review Analytics
- `GET /api/reviews/` - Monthly review trends and ratings
  - Query params: `start`, `end`, `properties`
  - Example: `/api/reviews/?start=2023-01-01&end=2023-12-31&properties=1,2`

### Lead Time Analysis
- `GET /api/leadtime/` - Booking lead time statistics and histogram
  - Query params: `start`, `end`, `properties`, `bins`
  - Example: `/api/leadtime/?start=2023-01-01&end=2023-12-31&bins=20`

## Database Schema

The PostgreSQL database includes the following models with proper relationships:

### Core Models
- **Property**: Property details with review metrics
  - `property_id` (unique), `property_name`, `reviews_count`, `average_review_score`
- **Reservation**: Booking records with revenue data
  - `reservation_id` (unique), `property` (FK), `guest_name`, `reservation_date`, `check_in`, `check_out`, `reservation_revenue`
- **Review**: Guest review records
  - `review_id` (unique), `property` (FK), `review_date`, `rating`
- **MaintenanceBlock**: Property maintenance periods
  - `maintenance_id` (unique), `property` (FK), `start_date`, `end_date`, `blocked_days`

### Key Relationships
- Property → Reservations (one-to-many)
- Property → Reviews (one-to-many)
- Property → MaintenanceBlocks (one-to-many)

## Usage Examples

### Access the Dashboard
Navigate to `http://localhost:8000` to view the interactive dashboard with:
- Date range filtering
- Property selection (single or multiple)
- Real-time chart updates
- Revenue, maintenance, review, and lead time analytics

### API Usage Examples

#### Get Revenue Data
```python
import requests

# Get revenue for specific properties
response = requests.get(
    "http://localhost:8000/api/revenue/",
    params={
        "start": "2023-01-01",
        "end": "2023-12-31",
        "properties": "1,2,3",
        "allocation": "nightly"
    }
)
data = response.json()
print(f"Total revenue: ${sum(item['revenue'] for item in data['time_series'])}")
```

#### Get Maintenance Impact
```python
response = requests.get(
    "http://localhost:8000/api/maintenance/",
    params={
        "start": "2023-01-01",
        "end": "2023-12-31",
        "properties": "all"
    }
)
data = response.json()
print(f"Total lost income: ${data['total_lost_income']}")
```

#### Get Review Trends
```python
response = requests.get(
    "http://localhost:8000/api/reviews/",
    params={
        "start": "2023-01-01",
        "end": "2023-12-31",
        "properties": "1,2"
    }
)
data = response.json()
# Process monthly review data
for month_data in data['series']:
    if month_data['avg_rating']:
        print(f"{month_data['month']}: {month_data['avg_rating']} ({month_data['count']} reviews)")
```

## Data Management

### Loading Sample Data
```bash
python manage.py load_json_data --json_path=/app/data/str_dummy_data_with_booking_date.json
```

### Data Structure
The application expects JSON data with the following structure:
```json
{
  "properties": [
    {
      "property_id": 1,
      "property_name": "Property Name",
      "reviews_count": 30,
      "average_review_score": 4.5
    }
  ],
  "reservations": [
    {
      "reservation_id": 1,
      "property_id": 1,
      "guest_name": "Guest Name",
      "reservation_date": "2023-01-01",
      "check_in": "2023-01-15",
      "check_out": "2023-01-20",
      "reservation_revenue": 500.00
    }
  ],
  "reviews": [...],
  "maintenance_blocks": [...]
}
```

## Development

### Project Structure
```
corzly-project/
├── analytics/           # Main Django app
│   ├── models.py       # Database models
│   ├── views.py        # API views and dashboard
│   ├── urls.py         # URL routing
│   └── management/     # Custom commands
├── config/             # Django settings
├── templates/          # HTML templates
├── data/              # Sample data files
├── static/            # Static files
└── docker-compose.yml # Container orchestration
```

### Code Quality
The project uses pre-commit hooks for code quality:
```bash
pre-commit install
pre-commit run --all-files
```

## Dashboard Screenshots

### All Properties View (August 1, 2025 - September 1, 2025)
![Dashboard - All Properties](screenshots/1.png)
*Comprehensive view showing revenue trends, property performance rankings, maintenance impact, review analytics, and lead time distribution across all properties for the specified period.*

### Single Property View - DarkMagenta Bungalow #17 (August 1, 2025 - September 1, 2025)
![Dashboard - DarkMagenta Bungalow #17](screenshots/2.png)
*Focused analysis of DarkMagenta Bungalow #17 showing detailed performance metrics, revenue patterns, maintenance blocks, guest reviews, and booking lead times for the specified period.*
