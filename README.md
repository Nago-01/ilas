# ILAS - Intelligent Learning Accountability System

A modular agent-based system for tracking and maintaining consistent learning habits while preventing burnout.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React + Vite)                      │
│    Dashboard │ Onboarding │ Log Time │ Weekly Check-in          │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                  AGENT ORCHESTRATOR                       │  │
│  │  Onboarding │ Tracking │ Pattern │ Performance │ Adapt   │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              CORE SERVICES (Shared)                       │  │
│  │     Config │ Email │ Scheduler │ Analytics               │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                   │
│         Supabase PostgreSQL │ Supabase Auth                     │
└─────────────────────────────────────────────────────────────────┘
```

## Agents

1. **Onboarding Agent** - Converts vague user inputs into realistic, structured plans (deterministic)
2. **Tracking Agent** - Collects time-based logs and tracks check-in patterns (deterministic)
3. **Pattern Recognition Agent** - Analyzes performance and generates contextual responses (hybrid: templates + LLM via Groq)
4. **Performance Tracking Agent** - Monitors trends and detects burnout signals (deterministic)
5. **Adaptation Agent** - **AGENTIC** - Learns user habits, reasons about patterns, and guides other agents

### Adaptation Agent (Agentic)

The Adaptation Agent is the brain of the system. It uses LLM-powered reasoning (via Groq) to:

- **Observe**: Analyze user's learning patterns, behaviors, and feedback
- **Learn**: Extract actionable patterns about habits, preferences, and limitations
- **Reason**: Make decisions about plan adjustments using chain-of-thought
- **Guide**: Provide instructions to other agents on how to best support the user

```
┌─────────────────────────────────────────────────────────────────┐
│                    ADAPTATION AGENT FLOW                         │
│                                                                  │
│  User Data ──► LLM Reasoning (Groq) ──► Learned Patterns        │
│                     │                        │                   │
│                     ▼                        ▼                   │
│              Plan Adjustment          Agent Guidance             │
│                     │                        │                   │
│                     ▼                        ▼                   │
│               Next Week Plan    ──►  Pattern Agent (tone)        │
│                               ──►  Performance Agent (thresholds)│
│                                                                  │
│  Memory: UserPattern table stores learned habits over time      │
└─────────────────────────────────────────────────────────────────┘
```

#### What It Learns:
- **Time Preferences**: Morning/afternoon/Evening productivity scores
- **Day Energy Patterns**: Which days work best for the user
- **Session Preferences**: Optimal session length, frequency
- **Stress Triggers**: What causes burnout
- **Recovery Patterns**: How the user recovers from intense periods

#### How It Guides Other Agents:
- **Pattern Agent**: Recommended response style (gentle/encouraging/protective), topics to focus on/avoid
- **Performance Agent**: Adjusted burnout sensitivity, intervention thresholds

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18 + Vite + TypeScript |
| Styling | Tailwind CSS |
| State | Zustand + React Query |
| Backend | FastAPI (Python 3.11+) |
| ORM | SQLAlchemy 2.0 |
| Database | PostgreSQL (Supabase) |
| Email | Resend |
| Scheduling | APScheduler |

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL (or Docker)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -e ".[dev]"

# Copy environment file
cp .env.example .env
# Edit .env with your settings

# Run the server
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

### Docker Setup

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## API Endpoints

### Authentication
- `POST /api/auth/signup` - Create account
- `POST /api/auth/signin` - Login
- `GET /api/auth/me` - Get current user

### Plans
- `POST /api/plans/onboard` - Complete onboarding
- `GET /api/plans/current` - Get current plan
- `PUT /api/plans/current` - Update plan

### Logs
- `POST /api/logs` - Log time
- `GET /api/logs` - Get logs
- `GET /api/logs/today` - Get today's log

### Check-ins
- `POST /api/checkins` - Submit check-in
- `GET /api/checkins/pending` - Get pending check-in
- `GET /api/checkins/history` - Get check-in history

### Insights
- `GET /api/insights/dashboard` - Get dashboard data
- `GET /api/insights/weekly-progress` - Get weekly progress
- `GET /api/insights/patterns` - Get patterns analysis
- `GET /api/insights/streak` - Get streak data
- `GET /api/insights/learned-patterns` - Get agent's learned patterns about user
- `GET /api/insights/agent-guidance` - Get agent's guidance for other agents

## Environment Variables

### Backend
```
DATABASE_URL=postgresql+asyncpg://user:pass@host:port/db
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=10080
ADMIN_EMAILS=["admin@example.com"]
CORS_ORIGINS=["http://localhost:5173"]
GROQ_API_KEY=your-groq-key (optional, for LLM responses)
RESEND_API_KEY=your-resend-key (optional, for emails)
```

## Project Structure

```
ilas/
├── backend/
│   ├── app/
│   │   ├── agents/         # 5 intelligent agents
│   │   ├── api/routes/     # API endpoints
│   │   ├── core/           # Config, database
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Email, scheduler
│   ├── config/
│   │   └── agents_config.yaml
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── hooks/          # API hooks
│   │   ├── lib/            # Utilities
│   │   ├── pages/          # Page components
│   │   ├── stores/         # Zustand stores
│   │   └── types/          # TypeScript types
│   └── package.json
└── docker-compose.yml
```

## License

MIT
