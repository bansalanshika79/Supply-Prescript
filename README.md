# SupplyPrescript
### Closed-Loop Prescriptive Analytics for Supply Chain Operations

SupplyPrescript is an AI-powered supply chain decision-support platform that combines predictive analytics and optimization to help businesses identify shipment delay risks and evaluate feasible corrective actions.

The platform uses an XGBoost-based machine learning model to estimate shipment delay probability and a SciPy-based optimization engine to recommend cost-conscious operational decisions.

---

## 1. Key Features

- **Shipment Delay Prediction:** Estimates the probability of shipment delays using an XGBoost model.
- **Prescriptive Analytics:** Evaluates feasible corrective actions using optimization.
- **Decision Recommendations:** Considers Air Freight, Secondary Supplier and Delay Final Product Launch.
- **Risk Classification:** Categorizes shipments into operational risk levels.
- **Shipment Management:** Provides shipment retrieval and filtering capabilities.
- **Decision History:** Supports recording and reviewing management decisions.
- **Interactive Dashboard:** Presents shipment insights, predictions and recommendations.
- **Secure Authentication:** Uses JWT-based authentication and protected API access.
- **INR-Based Cost Analysis:** Displays estimated operational costs in Indian Rupees.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Axios |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Machine Learning | XGBoost, Scikit-learn |
| Data Processing | Pandas, NumPy |
| Optimization | SciPy |
| Authentication | JWT, bcrypt |
| Testing | Pytest |
| Visualization | Recharts |

## 3. System Architecture

The application follows a frontend-backend architecture.

1. **Frontend:** React dashboard provides the user interface.
2. **API Layer:** FastAPI handles authentication, shipment data and application requests.
3. **Database Layer:** PostgreSQL stores application and operational records.
4. **Prediction Engine:** XGBoost estimates shipment delay probability.
5. **Optimization Engine:** SciPy evaluates feasible corrective actions.
6. **Decision Layer:** Presents recommendations for management review and decision recording.

## 4. Prescriptive Analytics Workflow

1. Retrieve shipment information.
2. Validate shipment inputs.
3. Prepare the required machine learning features.
4. Predict shipment delay probability.
5. Evaluate feasible operational alternatives.
6. Calculate estimated business costs.
7. Rank recommendations.
8. Present recommendations for management review.

**Important:** Recommendations are decision-support outputs. They do not imply automatic execution of operational changes.

## 5. Risk Classification

| Delay Probability | Risk Status |
|---|---|
| Below 0.30 | MONITOR |
| 0.30–0.60 | REVIEW |
| 0.60–0.80 | INTERVENTION |
| 0.80 and above | CRITICAL |

## 6. Project Structure

```text
SupplyPrescript/
│
├── backend/
│   └── app/
│       ├── api/
│       │   └── routes/
│       ├── core/
│       ├── database/
│       ├── schemas/
│       ├── services/
│       └── main.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── App.jsx
│   └── package.json
│
├── data/
│   └── Supply Dataset Cleaned.csv
│
├── models/
│   ├── supply_delay_model.pkl
│   └── model_features.pkl
│
├── src/
│   └── optimizer.py
│
├── tests/
├── requirements.txt
├── README.md
└── .gitignore
```

## 7. Dataset

The project uses a cleaned supply chain dataset containing approximately 10,000 records and 18 columns.

Important attributes include:

- Shipment ID
- Order Date
- Supplier
- Product
- Region
- Transport Mode
- Demand
- Inventory
- Lead Time
- Shipping Cost
- Weather Risk
- Supplier Reliability
- Supplier Capacity
- Expected Delivery Date
- Actual Delivery Date
- Delay Days
- Is Delayed

## 8. Installation and Setup

### Prerequisites

- Python
- Node.js and npm
- PostgreSQL
- Git

### Step 1: Clone the repository

```bash
git clone https://github.com/bansalanshika79/Supply-Prescript.git
cd SupplyPrescript
```

### Step 2: Set up the Python environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 3: Configure environment variables

Create a local `.env` file using the environment-variable names expected by the application.

Configure your PostgreSQL connection and authentication secret locally.

**Never commit `.env` or expose database credentials or authentication secrets.**

### Step 4: Start the backend

From the project root:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Step 5: Set up the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm.cmd run dev
```

Frontend:

`http://localhost:5173`

Keep both development servers running while using the application.

## 9. Authentication

SupplyPrescript implements JWT-based authentication.

Available authentication endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Register a user |
| POST | `/api/v1/auth/login` | Authenticate a user |
| GET | `/api/v1/auth/me` | Retrieve authenticated user details |

Protected requests use a Bearer access token.

## 10. Testing

The backend test suite uses Pytest.

Run tests from the project root:

```powershell
python -m pytest
```

The project has previously achieved **107 passing backend tests**.

Build the frontend for production:

```powershell
cd frontend
npm.cmd run build
```

## 11. Security and Reliability

- JWT-based authentication.
- Password hashing using bcrypt.
- Protected API endpoints.
- Role-based authorization support.
- Input validation using application schemas.
- Environment-based configuration.
- Automated backend testing.

## 12. Project Objective

SupplyPrescript aims to bridge the gap between predictive and prescriptive analytics.

Instead of only identifying potential supply chain delays, the platform evaluates possible corrective decisions and presents recommendations that support better operational planning.

---

**SupplyPrescript — From Predicting Delays to Prescribing Decisions.**
