SVP ChatBot — Setup

1) Requirements
- Python 3.8+
- MySQL server

2) Install Python requirements

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3) Create database and seed tables

On Windows (PowerShell or CMD with MySQL in PATH):

```bat
mysql -u root -p < sql\init.sql
```

Enter your MySQL password (the script creates `svp_chatbot` and required tables).

If you prefer to run the SQL manually, open a MySQL client and run the commands in `sql/init.sql`.

4) Run the Flask app

```bash
python app.py
```

By default the app connects to MySQL using the credentials configured in `app.py`:
- host: `localhost`
- user: `root`
- password: `Root@123`
- database: `svp_chatbot`

If your MySQL credentials differ, update the values in `app.py`.

5) Notes
- `college_info` stores question/answer pairs used by the fuzzy-matching logic.
- `chat_history` stores per-user messages; UI can save and reload threads using the provided endpoints.
- You can extend `sql/init.sql` with more Q&A rows relevant to the college.
