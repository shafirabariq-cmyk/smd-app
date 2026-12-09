# smd-app

Personal finance ledger for the command line: balances, spending and monthly reports from a CSV file.

## Run it

    uv run ledger balance
    uv run ledger spending

## Run it with Docker

The API, a PostgreSQL database and the web page, each in its own container.

1. Copy `.env.example` to `.env`, and in `.env` choose a password for the database:

        cp .env.example .env

2. Build the image of the API and start everything:

        docker compose up --build

3. Open the page at http://localhost:8080. The API is at http://localhost:8000/api.

4. The database starts empty. To load the CSV file, run the command line of your
   laptop with the URL of the database in the container (use the password of `.env`):

        DATABASE_URL=postgresql://ledger:<password>@localhost:5432/ledger uv run ledger import

Stop it with `docker compose down`. The data stays in the volume `pgdata` for the next
time; `docker compose down -v` deletes it.

## Roadmap

- Monthly report of income and spending
- A database instead of a CSV file
- A web API and a dashboard

## Author
shafirabariq-cmyk
