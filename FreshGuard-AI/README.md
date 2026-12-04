# FreshGuard AI

FreshGuard AI is a two-part produce inspection prototype. The Next.js frontend accepts an image and presents an inspection result; the FastAPI backend exposes authenticated inspection endpoints and uses MongoDB for inspection records.

## Run locally

```bash
cd frontend
npm install
npm run dev
```

In a second terminal:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:3000`. The backend runs the fruit freshness classifier from `krishna/cnn_model.pt`.
