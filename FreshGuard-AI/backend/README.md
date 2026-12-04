# FreshGuard AI Backend

FastAPI backend for authenticated, warehouse-scoped produce freshness inspections. It loads the fruit CNN at startup and does not fall back to mock predictions.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Start MongoDB locally (or run `docker compose up -d mongo`).
# Set MONGODB_URI if MongoDB is not running on localhost:27017.
python -m scripts.seed
uvicorn app:app --reload --port 8000
```

The backend loads `.env` from its own directory when settings are initialized. Values already set in the shell take precedence. `MONGODB_URI` defaults to `mongodb://localhost:27017/freshguard`; set `MONGODB_DATABASE` to override the database name.
The backend allows the production Vercel origin and both localhost development origins by default. `FRONTEND_URL` remains supported for compatibility; use the comma-separated `CORS_ORIGINS` environment variable for additional trusted origins. Origins are normalized for whitespace and trailing slashes. Wildcard origins, paths, and credential-bearing URLs are rejected.

Open `http://localhost:8000/docs` for the API documentation.

## Docker

```bash
docker compose up --build
```

The compose stack starts FastAPI and MongoDB. Seed the database inside the API container before using login:

```bash
docker compose exec api python -m scripts.seed
```

The Compose build context is the repository root so the Dockerfile can copy the backend and its sibling model directory. The models are copied into the image; no model bind mount is needed.

## Render deployment

Configure the Render web service with:

- Runtime: Docker
- Root Directory: leave blank (repository root). A Docker service rooted at `FreshGuard-AI/backend` cannot access the model files outside that directory.
- Dockerfile Path: `FreshGuard-AI/backend/Dockerfile`
- Docker Build Context Directory: `.` (repository root)
- Docker Command: leave blank so the image command uses Render's `PORT`

The required checkpoint is a Git LFS asset at `FreshGuard-AI/krishna/cnn_model.pt`. Install Git LFS locally, run `git lfs install`, then stage and push this model file with the code. Its LFS object must be available to the Render build; the Dockerfile rejects an unhydrated LFS pointer rather than starting with an invalid model.

Configure `MONGODB_URI` with the MongoDB Atlas connection string, `JWT_SECRET` with a strong random secret, `GEMINI_API_KEY` with a Google AI Studio API key, and `GEMINI_MODEL` (defaults to `gemini-2.5-flash`). The production Vercel origin and local development origins are already trusted; set `CORS_ORIGINS` only for additional comma-separated frontend origins. `FRONTEND_URL` remains supported for existing deployments. Set Vercel's `NEXT_PUBLIC_API_URL` to the deployed Render service URL (for example `https://your-api.onrender.com`). Keep the Gemini key exclusively in Render/backend environment variables; never use a `NEXT_PUBLIC_` variable for it. Do not commit `.env` files or place credentials in Docker build arguments.

Live camera inspection is a separate, authenticated Gemini Vision path at `POST /api/inspections/live-predict`. It accepts a JPEG frame, returns validated classification and optional normalized bounding-box coordinates (0–1000), and does not persist scan frames by default. Only an explicit save request stores the finalized frame and result in the existing warehouse inspection history; retries with the same idempotency key do not create duplicates. The feature requires a secure browser context (HTTPS in production; localhost is secure for local development) and camera permission. Gemini estimates visible external freshness only; it cannot establish internal rot, and its confidence is not calibrated.

## Inspection models

- `../krishna/cnn_model.pt` is a six-class fruit freshness classifier: fresh/rotten apples, bananas, and oranges. This checkpoint does not classify vegetables.
- The fruit classifier runs on CPU. Startup fails explicitly if its checkpoint is missing or invalid; predictions are never replaced with mock output.
- The default model path is derived from the backend source location with `pathlib.Path`. In the Docker image it resolves to `/krishna/cnn_model.pt`. Set `PRODUCE_MODEL_PATH` only when overriding that location.
- Fruit decisions use the classifier's predicted class and confidence; `ACCEPT_THRESHOLD` and `REVIEW_THRESHOLD` control when low-confidence predictions are sent for manual review.

The fruit checkpoint contains weight arrays but not its training script or preprocessing metadata. The backend uses the architecture implied by those array shapes and resizes RGB input to 224 × 224 with values scaled to [0, 1]. Confirm these preprocessing choices against the original training pipeline before relying on model accuracy.

The API requires a valid MongoDB connection and seeded users before login or saving results. `python -m scripts.seed` creates development-only warehouse accounts for dispatch manager (`EMP-1001`), quality manager (`EMP-1002`), dispatch manager (`EMP-1003`), rider (`EMP-1004`), and administrator (`EMP-1005`); each uses `demo123`. `EMP-1001` can access order status and dispatch/delivery operations only; API role checks prevent that account from inspecting, packing, or managing inventory. Do not use these credentials outside local development. Inspection results are saved as MongoDB documents; original images are saved under `uploads/`. `/api/health` checks MongoDB connectivity as well as reporting produce model status.

## Main endpoints

- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/inspections` (optional `order_id` links a model result to an order)
- `GET /api/inspections`
- `PATCH /api/inspections/{inspection_id}/decision` (quality-manager override with a reason)
- `GET /api/inventory`
- `GET /api/analytics/dashboard`
- `GET /api/reports/export`
- `GET /api/notifications`
- `GET /api/health`

## Order lifecycle API

The backend now persists the first connected warehouse workflow in MongoDB:

1. Create an order with `POST /api/orders`; the response includes a private `tracking_id` for sharing with the customer.
2. Inspect it with `POST /api/inspections` and include its `order_id`. ACCEPT creates a rule-based packing recommendation; REVIEW/REJECT creates an alert. REVIEW requires a quality-manager decision before packing or dispatch.
3. Complete packing through `PATCH /api/packing/{order_id}/status`. Completion requires at least one checklist item.
4. Manage riders with `GET/POST /api/riders` and `PATCH /api/riders/{rider_id}`. Create a dispatch with `POST /api/dispatch`; the backend checks inspection, packing, order state, and atomic rider availability.
5. Advance delivery state with `PATCH /api/dispatch/{dispatch_id}/status`. Store GPS/device or explicitly labeled demo location updates at `POST /api/delivery/{dispatch_id}/location`.
6. Submit temperature readings to `POST /api/temperature/readings?dispatch_id=...`. The default source is `DEMO`; real `DEVICE` readings require a configured `TELEMETRY_DEVICE_TOKEN` in `X-Device-Token`. Out-of-range data generates a persisted alert. Read or update category thresholds at `GET/PATCH /api/settings/temperature-thresholds`; updates require ADMIN.
7. Record transit events with `POST /api/transit/{dispatch_id}/events`. Severity is rule-derived from event magnitude, source is `DEMO` by default, and trusted device submissions require `X-Device-Token`. Warning/critical events create persisted alerts and lower the documented integrity score. Read/acknowledge/resolve alerts at `/api/alerts`.
8. Customers can use `GET /api/customer/orders/{tracking_id}` and submit one post-delivery feedback record with `POST /api/customer/feedback`.

All warehouse APIs require a bearer token. Role checks restrict quality overrides, packing, rider administration, dispatch, and delivery updates. Public customer routes expose only the tracking projection and require the unguessable tracking token; they do not return employee, inspection, or rider contact details. All timestamps are UTC. New collections are indexed by their lifecycle identifiers and common warehouse/time filters.

The location endpoint accepts GPS-provider updates. The Next.js telemetry page also provides an operator-controlled simulation that saves explicitly labeled `DEMO` locations, temperatures, and transit events through these endpoints. Its coordinates are fictional demonstration points, not GPS fixes or a street map. Real live tracking still requires configured hardware/location providers, a trusted `TELEMETRY_DEVICE_TOKEN`, and `source=GPS`/`source=DEVICE` submissions. Customer order tracking is available in the frontend at `/track` using the private token returned when an order is created.

Temperature ranges default to 2–8°C and can be overridden by produce category through the settings API. Critical alerts are raised when a reading exceeds the configured range by `TEMPERATURE_CRITICAL_MARGIN_C`. Transit severity thresholds use `SHOCK_WARNING_G` and `SHOCK_CRITICAL_G`; tilt and delay thresholds are rule defaults. Rider performance is computed from stored delivery and transit records, with no seeded performance metrics. Update the example environment file when changing global defaults.

`GET /api/analytics/dashboard` uses persisted records and accepts optional `date_from` / `date_to` ISO datetimes. The response includes inspection, order, packing, dispatch, delivery, temperature-alert, and transit-alert counts. Inspection and delivery analytics support the same date filters; temperature analytics can be filtered by dispatch and date. The connected frontend provides persisted analytics and report summaries, CSV export, order/packing/rider/dispatch workflows, alert management, and admin-only category temperature limits.
