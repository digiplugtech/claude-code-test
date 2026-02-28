# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Full-stack application with:
- **Backend**: Python FastAPI REST API
- **Frontend**: React (web application)
- **Mobile**: React Native (iOS/Android)

## Repository Structure

```
/
├── backend/              # FastAPI server
│   ├── app/             # Application code
│   ├── tests/           # Backend tests
│   ├── requirements.txt  # Python dependencies
│   └── main.py          # Entry point
├── frontend/            # React web app
│   ├── src/
│   ├── public/
│   └── package.json
├── mobile/              # React Native app
│   ├── src/
│   └── package.json
├── .env                 # Environment variables (not committed)
└── CLAUDE.md            # This file
```

## Development Setup

### Backend (FastAPI)

**Initial setup:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Run development server:**
```bash
python main.py
# or with auto-reload:
uvicorn app.main:app --reload
```

**Run tests:**
```bash
pytest
pytest tests/test_specific.py  # Run specific test file
pytest -v                       # Verbose output
```

**Add dependencies:**
```bash
pip install <package_name>
pip freeze > requirements.txt
```

### Frontend (React)

**Initial setup:**
```bash
cd frontend
npm install  # or yarn install / pnpm install
```

**Run development server:**
```bash
npm start
```

**Build for production:**
```bash
npm run build
```

**Run tests:**
```bash
npm test
```

### Mobile (React Native)

**Initial setup:**
```bash
cd mobile
npm install
```

**Run on iOS simulator:**
```bash
npm run ios
```

**Run on Android emulator:**
```bash
npm run android
```

**Run tests:**
```bash
npm test
```

## Architecture Notes

- **Backend**: Structure API routes in `app/` with organized routers. Use dependency injection for database and service layers.
- **Frontend**: Organize React components in feature-based folders. Use state management as needed (Context API, Redux, etc.).
- **Mobile**: Share code between web and mobile where possible using shared component logic.
- **API Communication**: Frontend/mobile communicate with backend via REST API endpoints.

## Environment Variables

- Backend API URL for frontend/mobile development: typically `http://localhost:8000` or configured in `.env`
- Database connection strings, API keys, and other secrets go in `.env` (never commit)
- Use `.env.example` to document required variables

## Common Development Tasks

**Start full-stack locally:**
- Terminal 1: `cd backend && python main.py`
- Terminal 2: `cd frontend && npm start`
- Terminal 3: `cd mobile && npm run ios` or `npm run android`

**Make backend API changes:**
1. Update FastAPI routes/models in `backend/app/`
2. Frontend/mobile client code will automatically work if API contract is maintained
3. Update types/interfaces in frontend/mobile to match new API responses

**Deploy considerations:**
- Backend: Typically deployed to cloud (Heroku, AWS, etc.)
- Frontend: Build and deploy to static hosting (Vercel, Netlify, etc.)
- Mobile: Build and deploy to App Store/Play Store

## Code Style & Conventions

- **Python**: Follow PEP 8. Use type hints. Use pytest for testing.
- **JavaScript/TypeScript**: Use consistent formatting (Prettier/ESLint). Use modern ES6+ syntax.
- **React**: Use functional components and hooks. Organize by features.
