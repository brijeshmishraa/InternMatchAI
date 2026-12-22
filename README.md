# InternMatch AI 🚀

> **AI-Powered Two-Sided Internship Platform connecting Students & Employers**

InternMatch AI is a modern two-sided platform that connects **Students** seeking PM Scheme & tech internships with **Employers & Recruiters** looking to post opportunities, review applicants, and hire talent. It uses AI semantic embeddings and ML ranking algorithms to deliver personalized internship matching, skill gap analysis, and automated ATS resume processing.

---

## Table of Contents

- [Overview & Architecture](#overview--architecture)
- [Key Features](#key-features)
  - [Student Portal](#1-student-portal)
  - [Employer & Recruiter Portal](#2-employer--recruiter-portal)
  - [Admin Portal](#3-admin-portal)
- [Technology Stack](#technology-stack)
- [System Architecture Diagram](#system-architecture-diagram)
- [API Documentation](#api-documentation)
- [Environment Variables](#environment-variables)
- [Quick Start Guide](#quick-start-guide)
- [Testing & Verification](#testing--verification)
- [License](#license)

---

## Overview & Architecture

InternMatch AI bridges the gap between candidates and recruiters through a high-performance web interface and an intelligent AI pipeline:

- **Students** create profiles, upload resumes for automated skill parsing, receive AI match recommendations, track applications, save bookmarked listings, and receive real-time status notifications.
- **Employers / Recruiters** register dedicated employer accounts, view real-time metrics, create/edit/close internship listings, review candidate cover letters, stream candidate resumes, and manage application statuses (Shortlist/Reject).
- **Admins** manage global platform state, system health, and candidate applications.

```mermaid
flowchart TD
    subgraph Users
        Student[Student Candidate]
        Employer[Employer / Recruiter]
        Admin[Platform Admin]
    end

    subgraph Frontend [Next.js 15 App Router]
        UI[React 19 UI Components]
        Zustand[Auth & App State]
        ReactQuery[TanStack React Query]
    end

    subgraph Backend [FastAPI Application]
        Auth[JWT Auth & Role Guard]
        ProfileAPI[Profile & Onboarding Router]
        EmployerAPI[Employer Portal Router]
        InternshipAPI[Internship Router]
        ApplicationAPI[Application Router]
        SavedAPI[Saved Internships Router]
        NotificationAPI[Notifications Router]
        ResumeAPI[Resume & ATS Router]
    end

    subgraph Services
        AIService[AI & Embedding Service\nSentence Transformers / LightGBM]
        Database[(Database\nPostgreSQL / SQLite)]
    end

    Student -->|HTTP / REST| UI
    Employer -->|HTTP / REST| UI
    Admin -->|HTTP / REST| UI

    UI --> Zustand
    UI --> ReactQuery
    ReactQuery -->|JSON API| Auth

    Auth --> ProfileAPI
    Auth --> EmployerAPI
    Auth --> InternshipAPI
    Auth --> ApplicationAPI
    Auth --> SavedAPI
    Auth --> NotificationAPI
    Auth --> ResumeAPI

    ProfileAPI --> Database
    EmployerAPI --> Database
    InternshipAPI --> Database
    ApplicationAPI --> Database
    SavedAPI --> Database
    NotificationAPI --> Database
    ResumeAPI --> Database
    ResumeAPI --> AIService
    InternshipAPI --> AIService
```

---

## Key Features

### 1. Student Portal
- **Registration & Role Auth**: Dedicated student signup with JWT authentication and secure session persistence.
- **Guided Onboarding**: 3-step onboarding flow for academic details, university/location info, skill management, and resume upload with server state synchronization.
- **AI Recommendation Engine**: Personalized match scores based on resume embeddings, candidate skill overlap, PM scheme eligibility, and ML ranking.
- **Internship Discovery**: Filter listings by domain sector, location, stipend range, duration, and remote options with full-text search and sorting.
- **Application Tracking**: One-click application submission with live status timeline tracking (Applied → Under Review → Shortlisted / Selected / Rejected).
- **Saved Internships**: Instant bookmarking with optimistic UI updates and backend persistence across devices.
- **Real-Time Notifications**: Unread notification counter, dropdown notifications list, and batch "Mark all as read" control.
- **Profile & Resume Manager**: Resume upload (PDF/DOCX), background skill extraction, and profile editing.

### 2. Employer & Recruiter Portal
- **Employer Role Authentication**: Role-based access control enforcing `user.role == "employer"` across all employer endpoints.
- **Employer Dashboard**: Real-time summary metrics covering Total Internships, Active Postings, and Total Applicants.
- **Posting & Management**:
  - **Post New Internship**: Modal form with Zod schema validation for sector, stipend, seats, GPA criteria, and remote settings.
  - **Edit Listing**: Update existing posting details with backend ownership verification.
  - **Close Posting**: Deactivate listings (`is_active = False`) to pause new candidate applications.
  - **Delete Listing**: Permanently remove owned listings.
- **Applicant Management**:
  - Filter applicants by status (Applied, Shortlisted, Rejected) or search by candidate name, email, or skill.
  - Candidate profile modal to inspect cover letters and candidate extracted skills.
  - Direct resume stream/preview (`/api/v1/resumes/{id}/file`).
  - Candidate status actions: **Shortlist Candidate** and **Reject Candidate** with database update and student notification trigger.
- **Cross-Tenant Security**: Strict backend ownership enforcement ensuring Employer A cannot view, edit, or alter candidates of Employer B.

### 3. Admin Portal
- Platform management interface for viewing candidate applications, site-wide stats, and system integrity.

---

## Technology Stack

### Frontend
- **Framework**: Next.js 15 (App Router) & React 19
- **Language**: TypeScript
- **Styling**: Tailwind CSS & Vanilla CSS Design System Variables
- **State Management**: Zustand & TanStack React Query (v5)
- **Icons & Animation**: Lucide React & Framer Motion
- **Analytics Charts**: Recharts
- **Validation**: Zod & React Hook Form

### Backend
- **Framework**: FastAPI (Async Python 3.12)
- **Database ORM**: SQLAlchemy 2.0 (Async Engine)
- **Database Migrations**: Alembic
- **Authentication**: PyJWT & Passlib (Bcrypt)
- **Validation & Schemas**: Pydantic v2

### Database & AI Engine
- **Database**: PostgreSQL (Production) / SQLite (Local Dev & Testing)
- **AI & ML**: Sentence Transformers (`all-MiniLM-L6-v2`), scikit-learn, LightGBM, PyTorch

---

## API Documentation

### Auth & User Management
- `POST /api/v1/auth/register` — Register student or employer account (`role`: `"student"` | `"employer"`)
- `POST /api/v1/auth/login` — Authenticate and receive JWT access token
- `GET /api/v1/auth/me` — Retrieve current user profile & role details

### Student Profile & Onboarding
- `GET /api/v1/profile/me` — Fetch current student profile with merged skills
- `PUT /api/v1/profile/me` — Update academic details, skills, location, and onboarding status

### Employer Portal
- `GET /api/v1/employer/stats` — Employer dashboard summary metrics
- `GET /api/v1/employer/internships` — List internships posted by logged-in employer
- `POST /api/v1/employer/internships` — Post a new internship listing
- `GET /api/v1/employer/internships/{id}` — Fetch specific employer internship
- `PATCH /api/v1/employer/internships/{id}` — Edit an employer internship
- `POST /api/v1/employer/internships/{id}/close` — Deactivate / close an internship listing
- `DELETE /api/v1/employer/internships/{id}` — Delete an internship listing
- `GET /api/v1/employer/internships/{id}/applicants` — List candidates for an employer internship
- `PATCH /api/v1/employer/applications/{app_id}/status` — Shortlist or reject a candidate

### Internships & Recommendations
- `GET /api/v1/internships/` — Browse & search active internships
- `GET /api/v1/internships/{id}` — Get internship details
- `GET /api/v1/recommendations/` — Get AI-ranked personalized recommendations

### Applications & Saved Internships
- `GET /api/v1/applications/` — List student's submitted applications
- `POST /api/v1/applications/` — Apply to an internship listing
- `DELETE /api/v1/applications/{id}` — Withdraw an application
- `GET /api/v1/saved/` — List student's bookmarked internships
- `POST /api/v1/saved/{id}` — Bookmark an internship (Idempotent)
- `DELETE /api/v1/saved/{id}` — Remove a bookmarked internship

### Notifications & Resumes
- `GET /api/v1/notifications/` — List user notifications
- `GET /api/v1/notifications/unread-count` — Get unread count badge
- `PATCH /api/v1/notifications/{id}/read` — Mark notification as read
- `PATCH /api/v1/notifications/read-all` — Mark all notifications as read
- `POST /api/v1/resumes/upload` — Upload resume (PDF/DOCX)
- `GET /api/v1/resumes/{id}/file` — View / stream resume file

---

## Environment Variables

### Backend Configuration (`backend/.env`)

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/internmatch
SECRET_KEY=your-super-secret-jwt-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
UPLOAD_DIR=./uploads
AI_SERVICE_URL=http://localhost:8001
```

### Frontend Configuration (`frontend/.env.local`)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## Quick Start Guide

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

FastAPI server runs at: **http://localhost:8000**  
Swagger API Docs available at: **http://localhost:8000/docs**

### 2. Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install

# Start Next.js development server
npm run dev
```

Frontend application runs at: **http://localhost:3000**

---

## Testing & Verification

The repository includes dedicated validation suites for all features:

```bash
cd backend

# 1. Run Employer Portal validation suite
python test_employer_flow.py

# 2. Run Student Existing Features suite (Onboarding, Saved, Notifications)
python test_task2_flow.py

# 3. Run Student Integration flow suite
python test_integration.py
```

Frontend type verification and production build:

```bash
cd frontend

# Run TypeScript compiler check
npx tsc --noEmit

# Build production bundle
npm run build
```

---

## License

MIT © InternMatch AI Team
