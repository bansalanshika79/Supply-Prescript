
# SupplyPrescript - Database Setup

## 1. Database Technology

- PostgreSQL 18
- SQLAlchemy 2.x
- Psycopg 3

## 2. Local Database Configuration

| Setting | Value |
|---|---|
| Database | supplyprescript_db |
| Host | localhost |
| Port | 5432 |
| Driver | psycopg |

## 3. Python Dependencies

Install the required packages:

```bash
python -m pip install sqlalchemy "psycopg[binary]" python-dotenv
```

## 4. Environment Configuration

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg://postgres:<PASSWORD>@localhost:5432/supplyprescript_db
```

Replace `<PASSWORD>` with your local PostgreSQL password.

Never commit `.env` or database credentials to GitHub.

## 5. Database Verification

The following setup steps have been completed:

- PostgreSQL 18 installation verified.
- PostgreSQL Windows service verified as running.
- Database connection verified.
- Project database created successfully.

## 6. Planned Integration

- SQLAlchemy connection manager.
- Decision persistence model.
- Transactional decision execution API.
- Decision audit and outcome tracking.
