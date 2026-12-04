# FreshGuard AI — Complete Technical Audit

**Audit date:** 2026-11-25  
**Repository:** `FreshGuard` / `Krishna98970/Fresh-Guard-AI`  
**Purpose:** Evidence-based technical source for a 50–60-page B.Tech project report.

## Executive Summary

FreshGuard AI is a Next.js and FastAPI warehouse application with an authenticated produce-inspection workflow and MongoDB persistence. It currently contains:

- A Next.js 16 / React 19 frontend.
- A FastAPI 1.0.0 API with JWT login, warehouse-scoped authorization, image upload, inspection history, inventory, analytics, reports, orders, packing, rider, dispatch, delivery, alert, telemetry-recording, and customer-tracking routes.
- MongoDB collections for users, warehouses, inspections, inventory, notifications, and the warehouse delivery lifecycle.
- A six-class PyTorch CNN implemented in source for fresh/rotten apples, bananas, and oranges.
- An Ultralytics YOLO inspection path for cardboard, but the supplied general YOLO checkpoint is not intended to provide cardboard-class detections.
- A separate in-memory/seeded frontend store and Next.js API route layer that exist in the repository but are distinct from the primary MongoDB/FastAPI workflow.

The primary evidence gap is runtime model validation: backend unit tests pass with stubbed model loading and the actual checkpoint loading at application startup was not observed in a successful live run. The frontend production build and TypeScript test suite were successfully executed during this audit.

---

# 1. Project Overview

## 1.1 Verified Project Purpose

The README and implementation describe a warehouse quality-control and order-lifecycle system. The authenticated backend allows warehouse personnel to:

1. Sign in using warehouse and employee credentials.
2. Upload produce images.
3. Run a configured PyTorch classifier or, for box mode, a YOLO detector.
4. Save inspection results in MongoDB.
5. Link inspections to warehouse orders.
6. Manage packing, riders, dispatches, delivery records, temperature readings, transit events, alerts, analytics, reports, and customer feedback.

The source therefore supports a broader warehouse operating system than a standalone image classifier.

## 1.2 Confirmed Project Objectives

- Provide role-aware warehouse authentication.
- Capture and validate image files.
- Run AI-assisted produce or cardboard inspection.
- Persist inspection decisions and quality records.
- Support the order-to-delivery lifecycle.
- Provide analytics and report output.
- Provide a customer tracking projection through an unguessable tracking identifier.

## 1.3 Problem and Proposed System

The problem statement should describe inconsistent or delayed manual produce quality checks and the lack of centralized warehouse inspection and delivery records. The implemented proposed system combines:

- Visual AI inspection.
- Warehouse authentication.
- MongoDB-backed records.
- Operational order and dispatch management.

This is not an end-to-end physical IoT system. Live GPS/device integration requires provider hardware or trusted device configuration.

## 1.4 Evidence Status

| Classification | Meaning |
|---|---|
| Verified | Confirmed by source and, where stated, an executable result |
| Partially implemented | Some code exists but runtime or integration evidence is incomplete |
| Mock/Demo | Code or UI uses seed, simulation, or fallback behavior |
| Static UI | Interface exists with no persistent or API-backed behavior |
| Not verified | Cannot be determined reliably from repository evidence |

---

# 2. Complete Project Structure

## 2.1 Top-Level Structure

| Path | Purpose |
|---|---|
| `src/app/` | Primary Next.js App Router pages and layouts |
| `src/components/` | Reusable application shell, workflow consoles, UI, demo, and layout components |
| `src/lib/` | API clients, database/store data, AI utilities, types, authentication, telemetry, and utility code |
| `src/app/api/` | Secondary Next.js API route handlers |
| `models/` | TypeScript model, training, evaluation, prediction, and taxonomy configuration |
| `scripts/test-all.ts` | Frontend/in-memory store test suite |
| `public/` | Static assets and sample images |
| `FreshGuard-AI/backend/` | Primary FastAPI, MongoDB, authentication, and AI inference backend |
| `FreshGuard-AI/frontend/` | Separate frontend application directory |
| `FreshGuard-AI/krishna/` | 158 MB cardboard checkpoint and 128 MB CNN checkpoint |
| `krishna/yolov8n.pt` | Supplied 6.2 MB general COCO YOLO checkpoint |
| `sql/` | SQL schema and seed artifacts |
| `.env.example` | Frontend API URL template |
| `.env.local` | Local frontend environment file; values must not be reproduced or disclosed |
| `package.json` | Root Next.js scripts and dependencies |
| `package-lock.json` | npm dependency lock |

## 2.2 Primary Frontend Entry Points

| File | Role |
|---|---|
| `src/app/layout.tsx` | Root layout and global document structure |
| `src/app/page.tsx` | Public landing page |
| `src/app/(auth)/login/page.tsx` | Authentication form |
| `src/app/dashboard/layout.tsx` | Authenticated dashboard shell |
| `src/components/freshguard-shell.tsx` | Navigation, logout, session, role redirects, and alerts |
| `src/app/inspect/page.tsx` | Image upload and inspection workflow |
| `src/app/history/page.tsx` | Persisted inspection history |
| `src/app/dashboard/page.tsx` | Authenticated dashboard metrics |

## 2.3 Primary Backend Entry Points

| File | Role |
|---|---|
| `FreshGuard-AI/backend/app.py` | FastAPI app, middleware, routers, startup model loading, exception handlers |
| `FreshGuard-AI/backend/core/config.py` | Environment-backed settings |
| `FreshGuard-AI/backend/core/database.py` | MongoDB client, database selection, indexes |
| `FreshGuard-AI/backend/core/security.py` | Password hashing, JWT creation and decoding |
| `FreshGuard-AI/backend/dependencies/auth.py` | Bearer-token authentication and active-user lookup |
| `FreshGuard-AI/backend/scripts/seed.py` | Warehouse, user, and demo rider seed |

## 2.4 Important Directories

### Backend routes

| File | Responsibility |
|---|---|
| `routes/auth.py` | Login and current-user endpoint |
| `routes/inspections.py` | Upload, create, list, retrieve, and override inspection decisions |
| `routes/inventory.py` | Inventory CRUD |
| `routes/analytics.py` | Dashboard and analytics aggregation |
| `routes/reports.py` | Report summary and CSV export |
| `routes/notifications.py` | Notifications |
| `routes/users.py` | Current-user profile operations |
| `routes/warehouse.py` | Current warehouse endpoint |
| `routes/health.py` | Database and model status |
| `routes/workflow.py` | Orders, packing, riders, dispatch, delivery, temperature, transit, alerts, and customer tracking |

### Backend services

| File | Responsibility |
|---|---|
| `services/image_service.py` | Validates and safely names image uploads |
| `services/inspection_service.py` | Routes single/box inspections to the appropriate model |
| `services/model_manager.py` | Loads CNN and YOLO checkpoints at startup |
| `services/model1_service.py` | PyTorch fruit classifier inference |
| `services/model2_service.py` | YOLO cardboard detector inference |
| `services/preprocessing.py` | Declared RGB resize helper |

---

# 3. Technology Stack

| Category | Technology | Verified Version | Use |
|---|---|---:|---|
| Frontend framework | Next.js | 16.3.4 | App Router application |
| UI library | React | 19.2.8 | Components and client state |
| Rendering API | React DOM | 19.2.8 | React rendering |
| Language | TypeScript | 5.x from package manifest | Frontend and TypeScript tooling |
| Styling | Tailwind CSS | 4.x | Utility styling |
| CSS integration | @tailwindcss/postcss | 4.x | Tailwind/PostCSS |
| Icons | lucide-react | 1.41.0 | Interface icons |
| Charts | recharts | 3.10.1 | Chart components |
| Validation | Zod | 4.5.4 | Inspection schema and fallback data validation |
| Animation | framer-motion | 13.2.0 | Interface animation |
| Backend framework | FastAPI | requirement >=0.115 | REST API |
| Server | Uvicorn | requirement >=0.30 | ASGI server |
| Database | MongoDB | Docker image 7 | Persistent warehouse records |
| Database driver | PyMongo | >=4.10 | MongoDB access |
| Authentication | python-jose | >=3.2 | JWT encode/decode |
| Password hashing | Passlib/bcrypt | Passlib >=1.7.4; bcrypt <4.1 | Password verification |
| AI | PyTorch | >=2.6,<3 | Fruit CNN |
| Vision | torchvision | >=0.21,<1 | PyTorch vision dependency |
| Detection | Ultralytics | >=8.3,<9 | YOLO inference |
| Image processing | Pillow | >=10.0 | Upload validation, resize, RGB conversion |
| Numeric processing | NumPy | >=1.26 | Checkpoint and tensor handling |
| Backend testing | pytest | >=8.0 | API/model/image unit tests |
| HTTP testing | httpx | >=0.27 | TestClient transport |
| JavaScript testing | tsx | 4.23.13 | Runs TypeScript test suite |
| Container runtime | Docker Compose | `docker-compose.yml` | API and MongoDB stack |
| Python image | python:3.11-slim | Dockerfile | Backend container |

The exact Python interpreter in the local virtual environment was 3.14 for executed tests, while the Docker configuration declares Python 3.11. Python 3.14 is not the Docker deployment baseline and should not be cited as the application-supported version without more evidence.

---

# 4. Frontend Analysis

## 4.1 Architecture

The frontend uses the Next.js App Router. Server components are used for some static pages, while interactive login, inspection, dashboard, inventory, settings, and console components explicitly use the `use client` directive.

State is primarily local React `useState`, `useEffect`, `useCallback`, and `useSyncExternalStore`. There is no Redux or equivalent global state package in the primary implementation. Authentication state is stored in browser `localStorage` for the access token and serialized user information.

## 4.2 Routing

| Route | Implementation |
|---|---|
| `/` | Public landing page |
| `/login` | Backend-connected credential form |
| `/forgot-password` | Static/client-only UI; no reset API call |
| `/register` | UI/demo behavior; no verified backend registration endpoint |
| `/dashboard` | Persisted dashboard metrics and recent inspections |
| `/dashboard/overview` | Redirect to `/dashboard` |
| `/dashboard/inspection` | Workflow console or demo route; status varies by component |
| `/inspect` | Backend-connected image upload and inference UI |
| `/history` | Backend-connected inspection history |
| `/inventory` | Backend-connected inventory list and create batch |
| `/analytics` | Backend workflow analytics console |
| `/dashboard/analytics` | Backend workflow analytics console |
| `/reports` | Backend report summary and CSV export |
| `/dashboard/reports` | Workflow reports console |
| `/settings` | Static preference UI with local visual save state |
| `/settings/profile` | Profile UI; verify backend persistence before claim |
| `/settings/security` | Security UI; verify backend persistence before claim |
| `/settings/team` | Team UI; verify backend persistence before claim |
| `/settings/thresholds` | Backend temperature-threshold console |
| `/dashboard/orders` | Persisted order lifecycle console |
| `/dashboard/packing` | Persisted packing console |
| `/dashboard/deliveries` | Persisted delivery lifecycle console |
| `/dashboard/riders` | Persisted rider management console |
| `/dashboard/telemetry` | Operator-controlled DEMO telemetry simulation |
| `/dashboard/alerts` | Persisted lifecycle alert console |
| `/track` | Public tracking projection using tracking ID |
| `/help` | Static FAQ/help page |
| `/admin` | Additional UI route; verify its backend/API integration before claim |

## 4.3 Authentication Flow

`src/app/(auth)/login/page.tsx` submits warehouse ID, employee ID, and password to `POST /api/auth/login`. On success it stores:

- `freshguard_access_token`
- `freshguard_auth_user`

`FreshGuardShell` redirects to `/login` if the token is absent. It does not perform a complete server-side token verification on every route. It uses the locally stored role to restrict navigation and redirect dispatch-manager accounts. Actual backend authorization remains enforced by bearer-token dependencies and role checks.

The "Remember me" checkbox is visually rendered but does not implement separate persistent-session behavior. The login page's Forgot Password text is not linked to the recovery route in the inspected component.

## 4.4 Inspection Upload

`src/app/inspect/page.tsx` provides:

- Single produce or box/batch selection.
- Drag-and-drop or file picker.
- Client-side MIME validation for JPEG, PNG, and WEBP.
- Client-side 10 MB size validation.
- Optional order ID linking.
- Image preview.
- Loading and API error display.
- Quality score, product, condition, confidence, defects, and decision display.

`src/lib/api.ts` sends the file as multipart form data to `POST /api/inspections`. The backend performs a second content and size validation. The preview URL is local object storage only and is not sent as a backend image URL.

## 4.5 Dashboard

`DashboardHome` loads:

- `/api/analytics/dashboard`
- `/api/inspections?limit=100`

It displays persisted totals, acceptance/review/rejection counts, ready-to-dispatch, in-transit, and alert information.

## 4.6 Inventory and History

The inventory page uses `/api/inventory` for list/create operations. It provides filtering and batch creation.

The history page uses `/api/inspections?limit=100`, local text filtering, and UTC date formatting.

## 4.7 Reports and Analytics

The report console uses report summary and CSV export APIs. Analytics functions call backend inspection, delivery, and temperature aggregation endpoints.

## 4.8 Next.js API Routes

The repository also contains Next.js route handlers under `src/app/api/` for:

- Orders
- Products
- Deliveries
- Feedback
- Alerts
- Analytics
- Inspection decision
- Inspection analyze
- Integration settings

These handlers must be audited as a separate integration surface before classifying every UI module. Some appear to read or persist the in-memory frontend store rather than proxying the FastAPI backend. Exact runtime behavior has not been verified end-to-end in this report. Do not assume they represent the MongoDB/FastAPI implementation.

## 4.9 Static or Demo Surfaces

- `src/lib/db/store.ts` and `src/lib/db/seed-data.ts` implement an in-memory/seeded demonstration store.
- `src/lib/ai/fallback-inspector.ts` implements fallback visual-inspection data and is exercised by `scripts/test-all.ts`.
- `src/components/demo/demo-controller.tsx` contains demonstration behavior.
- The telemetry page is explicitly labeled as DEMO and posts `source: "DEMO"` records.
- The forgot-password page changes local UI state only.
- Registration and profile/preferences UI should not be described as backend-authenticated unless persistence is demonstrated.

---

# 5. Backend Analysis

## 5.1 Entry Point

`FreshGuard-AI/backend/app.py` creates `FastAPI(title='FreshGuard AI API', version='1.0.0')`, registers CORS and routers, and loads models through `model_manager.load()` on the deprecated `startup` event.

The app can also start with:

```bash
python app.py
```

The Docker process uses Uvicorn.

## 5.2 CORS

CORS allows:

- One origin from `FRONTEND_URL`, default `http://localhost:3000`.
- All methods.
- All headers.
- Credentials.

No wildcard origin is configured.

## 5.3 Error Handling

The app includes custom handlers for:

- MongoDB duplicate key: HTTP 409.
- `PyMongoError`: HTTP 503.

The inspection endpoint returns HTTP 400 for invalid image content and HTTP 422 for invalid inspection type. Authentication failures return HTTP 401 or 403 where applicable.

## 5.4 Authentication API

| Method | Endpoint | Purpose | Request | Response | Source |
|---|---|---|---|---|---|
| POST | `/api/auth/login` | Warehouse credential login | Warehouse ID, employee ID, password | Access token and serialized user | `routes/auth.py` |
| GET | `/api/auth/me` | Get current authenticated user | Bearer token | Employee/role/warehouse fields | `routes/auth.py` |

Login verifies active employee, warehouse, warehouse membership, and bcrypt password hash.

## 5.5 Inspection API

| Method | Endpoint | Purpose | Request | Response | Source |
|---|---|---|---|---|---|
| POST | `/api/inspections` | Upload and inspect image | Multipart image plus optional type/batch/order | Inspection record | `routes/inspections.py` |
| GET | `/api/inspections` | List/search/paginate inspections | Search, status, page, limit | Data array and pagination metadata | `routes/inspections.py` |
| GET | `/api/inspections/{inspection_id}` | Retrieve one inspection | ID | Inspection record | `routes/inspections.py` |
| PATCH | `/api/inspections/{inspection_id}/decision` | Review-only decision override | Decision and reason | Updated inspection/order state | `routes/inspections.py` |

## 5.6 Inventory API

| Method | Endpoint | Purpose | Source |
|---|---|---|---|
| GET | `/api/inventory` | List warehouse inventory | `routes/inventory.py` |
| POST | `/api/inventory` | Create inventory batch | `routes/inventory.py` |
| GET | `/api/inventory/{item_id}` | Retrieve inventory item | `routes/inventory.py` |
| PUT | `/api/inventory/{item_id}` | Update inventory item | `routes/inventory.py` |

## 5.7 Analytics and Reports

| Method | Endpoint | Purpose | Source |
|---|---|---|---|
| GET | `/api/analytics/dashboard` | Warehouse dashboard metrics | `routes/analytics.py` |
| GET | `/api/analytics/inspections` | Inspection analytics | `routes/analytics.py` |
| GET | `/api/analytics/deliveries` | Delivery analytics | `routes/analytics.py` |
| GET | `/api/analytics/temperature` | Temperature analytics | `routes/analytics.py` |
| GET | `/api/reports/summary` | Report summary | `routes/reports.py` |
| GET | `/api/reports/export` | CSV inspection report | `routes/reports.py` |

## 5.8 Other Verified Routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | MongoDB ping plus model status |
| GET/PATCH | `/api/users/me` or `/api/users/me` | Current-user profile route; exact route names are in `routes/users.py` |
| GET | `/api/warehouse/me` | Current warehouse route |
| GET | `/api/notifications` | Notifications |
| PATCH | `/api/notifications/{notification_id}/read` | Mark notification read |
| POST | `/api/orders` | Create order |
| GET | `/api/orders` | List warehouse orders |
| GET | `/api/packing` | List packing records |
| PATCH | `/api/packing/{order_id}/status` | Update packing state |
| GET/POST | `/api/riders` | List/create riders |
| PATCH | `/api/riders/{rider_id}` | Update rider |
| GET | `/api/riders/{rider_id}/performance` | Rider performance |
| GET/PATCH | `/api/settings/temperature-thresholds` | Read/update category temperature thresholds |
| POST | `/api/dispatch` | Create dispatch |
| GET | `/api/dispatch` | List dispatches |
| GET | `/api/dispatch/eligible` | Eligible orders |
| GET/PATCH | `/api/dispatch/{dispatch_id}/status` | Retrieve or update dispatch |
| GET | `/api/delivery/{dispatch_id}` | Delivery summary |
| GET | `/api/delivery/{dispatch_id}/history` | Location history |
| POST | `/api/delivery/{dispatch_id}/location` | Add location reading |
| POST | `/api/temperature/readings` | Add temperature reading |
| GET | `/api/temperature/{dispatch_id}` | Temperature readings |
| POST/GET | `/api/transit/{dispatch_id}/events` | Add/list transit events |
| GET | `/api/alerts` | List alerts |
| PATCH | `/api/alerts/{alert_id}/acknowledge` | Acknowledge alert |
| PATCH | `/api/alerts/{alert_id}/resolve` | Resolve alert |
| GET | `/api/customer/orders/{tracking_id}` | Public tracking projection |
| POST | `/api/customer/feedback` | Post-delivery feedback |

The exact path for dispatch detail is `/api/dispatch/{dispatch_id}`. Route implementations and authorization are in `FreshGuard-AI/backend/routes/workflow.py`.

## 5.9 Role Authorization

`_require_role()` in `routes/workflow.py` and route-level checks restrict operations.

Verified principles:

- Dispatch managers cannot perform inspection, packing, inventory, or quality-manager operations.
- Quality-manager and admin roles can override review decisions.
- Temperature-threshold updates require ADMIN.
- Warehouse APIs require bearer authentication.
- Customer routes use the tracking ID and do not expose employee, rider, or inspection details.

---

# 6. AI/ML Analysis

## 6.1 Fruit CNN

### Verified Architecture

`FruitFreshnessCNN` in `services/model1_service.py` implements:

- `Conv2d(3,32,3)` plus ReLU and max pooling.
- `Conv2d(32,64,3)` plus ReLU and max pooling.
- `Conv2d(64,128,3)` plus ReLU and max pooling.
- Flatten.
- `Linear(86528,256)` plus ReLU.
- `Linear(256,6)`.

This is the only verified architecture in source. It is a six-output CNN classifier.

### Checkpoints

| File | Location | Verified Information |
|---|---|---|
| `cnn_model.pt` | `FreshGuard-AI/krishna/cnn_model.pt` | 128 MB; loaded as a PyTorch-style ZIP/Pickle checkpoint by `load_fruit_checkpoint()` |
| `cardboard_best_model.pt` | `FreshGuard-AI/krishna/cardboard_best_model.pt` | 158 MB; present but current backend configuration defaults to it, unless overridden |
| `yolov8n.pt` | `krishna/yolov8n.pt` | 6.2 MB general YOLO checkpoint; supplied as the example cardboard path in `.env.example` |

The `cardboard_best_model.pt` checkpoint was not directly identified as a verified cardboard-trained model through source or load testing. The backend README explicitly describes `yolov8n.pt` as a general COCO model.

## 6.2 CNN Loading

`model_manager.load()`:

1. Resolves the produce checkpoint path.
2. Resolves the cardboard checkpoint path.
3. Requires both files to exist.
4. Reads the fruit checkpoint dictionary and NumPy state list.
5. Instantiates `FruitFreshnessCNN`.
6. Validates weight shapes.
7. Converts NumPy arrays to the configured PyTorch tensors.
8. Calls `eval()`.
9. Loads the YOLO checkpoint with `YOLO(path, task='detect')`.

Startup fails explicitly if either checkpoint file is missing.

The checkpoint parser is restricted to a custom list of NumPy/Pickle value types. It is not a standard `torch.load()` implementation.

## 6.3 Preprocessing

For single/fruit inspection:

- Open with Pillow.
- Convert to RGB.
- Resize to 224 x 224 using bilinear resampling.
- Convert NumPy values to float32.
- Divide by 255.
- Change tensor layout from HWC to CHW.
- Add a batch dimension.

The backend README warns that normalization and preprocessing metadata are not contained in the fruit checkpoint and should be confirmed against the original training pipeline. Preprocessing matches the source implementation, not a verified training pipeline.

## 6.4 Output and Decision Logic

The six class names must be supplied by the checkpoint as a list. The code expects names beginning with `fresh` or `rotten`.

Prediction logic:

- Apply softmax.
- Select the argmax class.
- Derive product by removing `fresh` or `rotten` prefixes.
- Set condition to Fresh or Rotten.
- Convert model confidence to percentage.
- For fresh predictions, quality score equals confidence.
- For rotten predictions, quality score equals `1-confidence`.
- Decision:
  - REVIEW if confidence is below the review threshold.
  - ACCEPT if Fresh and confidence meets the accept threshold.
  - REJECT if Rotten.
  - Otherwise REVIEW.

The default settings are:

- Accept threshold: 0.85.
- Review threshold: 0.60.

The inspect UI converts these values to displayed percentages, but the backend stores and applies the thresholds.

## 6.5 Box/Cardboard Detection

For box/batch mode:

- Load the YOLO checkpoint.
- Identify only configured cardboard class names.
- Run YOLO prediction with 640 px input, CPU device, IoU 0.45, and a 0.01 model confidence floor.
- Discard detections below 50%.
- Return detection boxes and labels.
- Always set decision to REVIEW.
- The result is persisted but remains review status, even if detections are found.

The supplied general COCO YOLO names do not include cardboard, so the code returns REVIEW and a limitation message. It will not relabel people or unrelated COCO objects as cardboard.

## 6.6 Implemented vs Not Implemented AI Features

| Feature | Status | Evidence |
|---|---|---|
| Rotten/fresh fruit image classification | Source implemented; runtime not fully verified | `model1_service.py`, CNN checkpoint |
| Six fruit classes | Implemented contract | Apple, banana, orange × fresh/rotten in source documentation/tests |
| Visible surface defect detection | Only classifier/rotten-label output | No defect segmentation or object bounding-box model for produce |
| Internal defect detection | Not implemented | UI warns this requires specialized imaging |
| Quality rating generation | Implemented as confidence-derived score | `model1_service.py` |
| Accept/Review/Reject | Implemented | Backend decision logic and override route |
| Cardboard detection | Implemented only if the loaded YOLO model contains cardboard classes | `model2_service.py` |
| Supplied general YOLO cardboard detection | Not implemented | General COCO model limitation |
| AI accuracy claims | Not verified | No metrics or training history with reliable runtime evidence |

---

# 7. Database Analysis

## 7.1 MongoDB Configuration

MongoDB is configured by `MONGODB_URI`. The default database URI is `mongodb://localhost:27017/freshguard`. The database name is:

- Taken from `MONGODB_DATABASE` if set.
- Otherwise taken from the URI path.
- Otherwise `freshguard`.

The MongoDB client uses a 5-second server-selection timeout and timezone-aware values.

Docker Compose uses MongoDB 7, port 27017, and a persistent named volume.

## 7.2 Verified Collections

| Collection | Main Fields / Purpose | Evidence |
|---|---|---|
| `warehouses` | `warehouse_id`, name, location, active state, created timestamp | Seed, database indexes |
| `users` | employee ID, warehouse ID, name, email, password hash, role, active state | Auth and seed |
| `inspections` | inspection ID, employee/warehouse IDs, type, batch/order, image path, product, condition, confidence, quality score, grade, decision, defects, detections | Inspection route |
| `inventory` | batch ID, warehouse, product, quantity, unit, status, quality score, received timestamp | Inventory route |
| `notifications` | notification ID, user/warehouse, content, read state, timestamps | Notification route |
| `orders` | order ID/number, tracking ID, customer fields, items, status, inspection/packing/dispatch status, history | Workflow route |
| `packing_records` | packing ID, order/warehouse, status, recommendation, checklist/package fields | Workflow route |
| `riders` | rider ID, employee ID, warehouse, name, phone, availability, active state | Seed/workflow route |
| `dispatches` | dispatch ID, order/rider/warehouse, route, priority, status, timestamps | Workflow route |
| `delivery_tracking` | dispatch/location records, latitude, longitude, source, timestamps | Workflow route |
| `temperature_readings` | dispatch, temperature, source, threshold context, timestamps | Workflow route |
| `transit_events` | dispatch, event type, description, magnitude, severity, source, timestamps | Workflow route |
| `alerts` | warehouse, category, severity, message, order/dispatch references, read/resolved state | Inspection/workflow route |
| `customer_feedback` | order, tracking, rating, feedback fields, timestamps | Workflow route |

The exact implementation fields should be confirmed against `routes/workflow.py` and its collection writes before using the report as a formal schema. The table above contains verified collection names and conceptual fields.

## 7.3 Relationships

Primary identifiers and references:

- User → Warehouse: `warehouse_id`.
- Inspection → Warehouse: `warehouse_id`.
- Inspection → Employee: `employee_id`.
- Inspection → Order: optional `order_id`.
- Order → Inspection: `inspection_id`.
- Packing record → Order: `order_id`.
- Dispatch → Order and Rider: `order_id`, `rider_id`.
- Delivery tracking, temperature readings, and transit events → Dispatch: `dispatch_id`.
- Feedback → Order: `order_id`.
- Alerts → Warehouse and optional order/dispatch references.

MongoDB is document-oriented. These are application-level references rather than database-enforced foreign keys.

## 7.4 Indexes

The implementation creates indexes for:

- Unique warehouse ID.
- Unique employee and email.
- Unique inspection ID.
- Warehouse and time-based inspection queries.
- Batch ID and inventory warehouse/time.
- Notification user/time.
- Order ID, order number, and tracking ID.
- Packing order/status.
- Rider warehouse/rider.
- Dispatch ID/order/warehouse/status.
- Tracking, temperature, transit, and alert time queries.
- Unique customer feedback per order.

## 7.5 Not Verified

- Live MongoDB connection during this audit was not verified.
- Actual document counts and data were not queried.
- Whether MongoDB is running locally or in a deployment was not verified.

---

# 8. Authentication and Security

## 8.1 JWT

`core/security.py` creates a JWT with:

- Subject: employee ID.
- Expiry: eight hours after creation.
- Algorithm: HS256.

`decode_subject()` verifies the same HS256 algorithm and configured JWT secret.

## 8.2 Passwords

Passwords are hashed and verified through Passlib's bcrypt context.

Seed users are development-only and must not be used outside local development. Their credential values are omitted from this report.

## 8.3 Protected Routes

Protected routes use `OAuth2PasswordBearer` and `get_current_user()`. The dependency:

1. Decodes bearer token subject.
2. Finds an active user.
3. Finds its warehouse.
4. Attaches warehouse data.

## 8.4 Authorization

Authorization is enforced in route functions using role strings such as:

- `ADMIN`
- `QUALITY_MANAGER`
- `WAREHOUSE_EMPLOYEE`
- `DISPATCH_MANAGER`
- `RIDER`

Frontend route restrictions exist but should not be considered the security boundary.

## 8.5 Secret Management

Secret-bearing environment variables include `JWT_SECRET`, MongoDB URI, and telemetry device token. Example files contain placeholders or local development values. Actual values must not be reproduced in the report.

## 8.6 Upload Security

The backend validates size and content format. It does not rely solely on the MIME header:

- Pillow opens and verifies the file.
- The accepted Pillow formats are JPEG, PNG, and WEBP.
- Files receive UUID-based names.
- Original files are stored in the uploads directory.

## 8.7 Security Limitations

- The forgot-password workflow is UI-only.
- Registration is not a verified backend-authenticated workflow.
- Frontend session checks rely on browser local storage and UI state.
- API routes in Next.js may need separate authorization review.
- The default JWT secret and local demo credentials must never be deployed unchanged.

---

# 9. Complete User Workflow

## 9.1 Actual Inspection Workflow

```mermaid
flowchart TD
  A[Warehouse employee opens application] --> B[Login page]
  B --> C{Credential and warehouse validation}
  C -->|Valid| D[Store JWT and user in localStorage]
  C -->|Invalid| E[Show login error]
  D --> F[Dashboard loads persisted metrics]
  F --> G[Open /inspect]
  G --> H[Select single produce or box mode]
  H --> I[Client validates MIME and size]
  I -->|Invalid| J[Show upload error]
  I -->|Valid| K[Create local object URL preview]
  K --> L[POST multipart image to FastAPI]
  L --> M[Backend validates and saves original image]
  M --> N[inspect_image routes to CNN or YOLO]
  N --> O[Generate decision and quality fields]
  O --> P[Save inspection in MongoDB]
  P --> Q[Return serialized result]
  Q --> R[Display result in inspection page]
```

## 9.2 Order-Linked Inspection

If `order_id` is supplied:

1. The backend verifies the order belongs to the current warehouse.
2. The order must have inspection status `PENDING`.
3. The inspection is saved.
4. The order is updated to `COMPLETED`.
5. ACCEPT creates a pending packing record and recommendation.
6. REVIEW or REJECT creates a quality alert.
7. Quality manager or admin may override a REVIEW decision with a reason.

## 9.3 Failure Behavior

| Failure | Behavior |
|---|---|
| Invalid file type/content | HTTP 400 or client-side validation message |
| File above size limit | HTTP 400 or client-side message |
| Invalid credentials | HTTP 401 with invalid credentials detail |
| Backend unavailable | Frontend catches fetch failure and displays error |
| Missing model checkpoint | Model startup raises `FileNotFoundError` |
| Model weight mismatch | `ValueError` during checkpoint loading |
| YOLO no cardboard class | REVIEW result with limitation detail |
| Database unavailable | HTTP 503 or route/PyMongo exception handling |
| Duplicate MongoDB key | HTTP 409 |
| Unauthorized role | HTTP 403 |
| Expired/invalid JWT | HTTP 401 |

---

# 10. Deployment and Execution

## 10.1 Confirmed Frontend Commands

From the repository root:

```bash
npm install
npm run dev
npm run build
npm start
npm test
npm run train
npm run eval
```

The audit successfully executed:

- `npm test`
- `npm run build`

The build produced a Next.js production build and generated 43 static pages with dynamic routes.

## 10.2 Confirmed Backend Commands

```bash
cd FreshGuard-AI/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m scripts.seed
uvicorn app:app --reload --port 8000
```

Backend tests executed successfully:

```bash
cd FreshGuard-AI/backend
.venv/bin/python -m pytest -q
```

Result: 26 passed, 3 warnings.

The root `python -m pytest -q` command was not usable because `python` was not on the shell path. The project virtual environment command was used successfully.

## 10.3 MongoDB and Docker

Local MongoDB:

```bash
mongod
```

Or Docker Compose:

```bash
cd FreshGuard-AI/backend
docker compose up --build
docker compose exec api python -m scripts.seed
```

Compose provides:

- FastAPI on port 8000.
- MongoDB 7 on port 27017.
- Persistent `freshguard-mongo` volume.
- MongoDB health check.
- Read-only model directory mount.
- Persistent upload bind mount.

Docker deployment was configured but not started during this audit.

## 10.4 Environment Variables

Frontend:

- `NEXT_PUBLIC_API_URL`

Backend:

- `MONGODB_URI`
- `MONGODB_DATABASE`
- `JWT_SECRET`
- `PRODUCE_MODEL_PATH`
- `CARDBOARD_MODEL_PATH`
- `FRONTEND_URL`
- `MAX_UPLOAD_SIZE_MB`
- `ACCEPT_THRESHOLD`
- `REVIEW_THRESHOLD`
- `TEMPERATURE_MIN_C`
- `TEMPERATURE_MAX_C`
- `TEMPERATURE_CRITICAL_MARGIN_C`
- `SHOCK_WARNING_G`
- `SHOCK_CRITICAL_G`
- `TELEMETRY_DEVICE_TOKEN`

Actual secret values must not be included in the report or reproduced.

## 10.5 Deployment Status

| Component | Status |
|---|---|
| Next.js production build | Verified successful |
| Vercel configuration | No dedicated Vercel config file found |
| Public frontend deployment | Not verified |
| FastAPI Docker configuration | Implemented |
| FastAPI deployment service | Not verified |
| MongoDB Docker configuration | Implemented |
| MongoDB cloud deployment | Not verified |
| Model checkpoint container mount | Configured |
| Telemetry hardware integration | Not implemented/configuration-dependent |

---

# 11. Software Testing

## 11.1 Executed Tests

### Backend

The backend virtual environment pytest suite ran successfully:

- **26 tests passed**
- **3 warnings**

The warnings were:

- `httpx2`/Starlette TestClient deprecation.
- FastAPI `@app.on_event('startup')` deprecation.
- FastAPI application on-event deprecation.

Test files:

- `tests/test_health.py`
- `tests/test_image_service.py`
- `tests/test_model_services.py`

Coverage includes:

- Health response with mocked model loading.
- Database unavailable response and CORS-readable error.
- Invalid image rejection.
- Valid image safe name.
- Stubbed produce classifier output.
- Low-confidence review.
- Cardboard detections.
- Low-confidence cardboard.
- Generic YOLO checkpoint limitation.
- Inspection-type routing.

The model tests use fake model classes and monkeypatches. They do not validate the real CNN or YOLO checkpoint weights.

### Frontend/In-Memory

`npm test` ran successfully:

- Product and order seed assertions.
- CRUD store assertions.
- Fallback inspection decisions.
- Zod output validation.
- Inspection-to-order status transitions.
- Packing lifecycle.
- Delivery lifecycle.
- Telemetry physics.
- Speed-bump alerts.
- Feedback.
- Audit-log assertions.

These tests primarily exercise `src/lib/db/store.ts`, fallback AI, and physics code. They do not prove MongoDB/FastAPI integration.

### Production Build

`npm run build` compiled successfully:

- 43 routes/pages generated.
- TypeScript completed successfully.
- Static and dynamic route output was generated.

## 11.2 Test Case Table

| Test ID | Scenario | Input | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| BT-01 | Backend health | Mocked healthy DB and models | HTTP 200 and status fields | 200 in test | PASS |
| BT-02 | Database unavailable | Login request with DB exception | HTTP 503, CORS header | Verified in test | PASS |
| BT-03 | Invalid image | Text bytes | ValueError | Verified in test | PASS |
| BT-04 | Valid PNG | 4×4 PNG | Safe generated PNG path | Verified in test | PASS |
| BT-05 | Produce classify | Fake softmax logits | ACCEPT, Banana, Fresh | Verified in test | PASS |
| BT-06 | Low-confidence produce | Uniform logits | REVIEW | Verified in test | PASS |
| BT-07 | Cardboard detect | Fake cardboard box | REVIEW and item | Verified in test | PASS |
| BT-08 | Low-confidence cardboard | 20% fake box | No item, REVIEW | Verified in test | PASS |
| BT-09 | Generic YOLO | COCO names | No cardboard relabeling | Verified in test | PASS |
| FT-01 | Store seed and CRUD | Seed/store operations | Seeded counts and mutations | Verified by `npm test` | PASS |
| FT-02 | Fallback produce | Filename-based fallback inputs | APPROVED/REJECTED rules | Verified by `npm test` | PASS |
| FT-03 | Delivery lifecycle | Order, packing, dispatch-like state | Status transitions | Verified by `npm test` | PASS |
| FT-04 | Telemetry physics | Normal and speed-bump ticks | Dynamic metrics and alert | Verified by `npm test` | PASS |
| FB-01 | Next production build | `npm run build` | Successful compile | 43 routes generated | PASS |

## 11.3 Missing Test Evidence

- Real model checkpoint loading.
- Real CNN inference.
- Real YOLO cardboard inference.
- MongoDB CRUD integration.
- Login with live database.
- JWT expiry.
- Protected-route authorization.
- File upload API.
- Playwright/browser tests.
- Mobile UI tests.
- Production deployment tests.

---

# 12. System Diagrams

## 12.1 System Architecture

```mermaid
flowchart LR
  U[Warehouse User] --> N[Next.js 16 Frontend]
  C[Customer] --> P[Public Customer Tracking Page]
  N -->|Bearer JWT and REST| F[FastAPI Backend]
  P -->|Tracking ID| F
  F -->|PyMongo| M[(MongoDB)]
  F --> CNN[Six-Class PyTorch CNN]
  F --> YOLO[Ultralytics YOLO]
  F --> UP[Upload Directory]
```

## 12.2 DFD Level 0

```mermaid
flowchart LR
  EMP[Warehouse Employee] -->|Credentials, images, operations| SYS[FreshGuard AI]
  SYS -->|Metrics, decisions, records| EMP
  CUSTOMER[Customer] -->|Tracking ID, feedback| SYS
  SYS -->|Tracking projection| CUSTOMER
  DB[(MongoDB)] <--> |Read/write warehouse data| SYS
  MODEL[AI Model Files] -->|Predictions| SYS
```

## 12.3 DFD Level 1

```mermaid
flowchart TD
  EMP[Warehouse Employee] --> AUTH[1. Authenticate]
  AUTH --> DB[(Users/Warehouses)]
  EMP --> UPLOAD[2. Upload produce image]
  UPLOAD --> VALID[3. Validate and save image]
  VALID --> AI[4. AI inspection]
  AI --> CNN[Freshness CNN]
  AI --> YOLO[Cardboard YOLO]
  AI --> RESULT[5. Generate decision]
  RESULT --> INS[(Inspections)]
  RESULT --> ORDER[6. Update linked order]
  ORDER --> PACK[(Packing Records)]
  ORDER --> ALERT[(Alerts)]
  EMP --> OPS[7. Warehouse operations]
  OPS --> ORDERS[(Orders)]
  OPS --> RIDERS[(Riders)]
  OPS --> DISPATCH[(Dispatches)]
```

## 12.4 Use Case Diagram

```mermaid
flowchart LR
  EMP((Warehouse Employee))
  QM((Quality Manager))
  DM((Dispatch Manager))
  ADMIN((Administrator))
  CUSTOMER((Customer))

  EMP --> UC1[Login]
  EMP --> UC2[Inspect produce]
  EMP --> UC3[View inventory]
  EMP --> UC4[View history]
  QM --> UC5[Override review decision]
  DM --> UC6[Manage dispatches]
  DM --> UC7[Update delivery status]
  ADMIN --> UC8[Manage temperature thresholds]
  CUSTOMER --> UC9[Track order]
  CUSTOMER --> UC10[Submit feedback]
```

## 12.5 Class Diagram

```mermaid
classDiagram
  class FruitFreshnessCNN {
    +features Sequential
    +classifier Sequential
    +forward(image)
    +load_checkpoint(weights)
  }
  class ModelManager {
    +produce_model
    +cardboard_model
    +produce_classes
    +status
    +load()
  }
  class Settings {
    +mongodb_uri
    +mongodb_database
    +jwt_secret
    +produce_model_path
    +cardboard_model_path
    +accept_threshold
    +review_threshold
  }
  class Inspection {
    +inspection_id
    +employee_id
    +warehouse_id
    +product
    +confidence
    +quality_score
    +decision
    +defects
  }
  class Order {
    +order_id
    +order_number
    +tracking_id
    +status
    +inspection_status
    +packing_status
  }
  ModelManager --> FruitFreshnessCNN
  ModelManager --> Settings
  Order --> Inspection
```

## 12.6 Sequence Diagram: Produce Inspection

```mermaid
sequenceDiagram
  actor Employee
  participant UI as Next.js Inspect Page
  participant API as FastAPI
  participant FS as Upload Service
  participant AI as Inspection Service
  participant CNN as Fruit CNN
  participant DB as MongoDB

  Employee->>UI: Select image and click Run
  UI->>UI: Validate type and size
  UI->>API: POST multipart /api/inspections
  API->>API: Validate bearer token and role
  API->>FS: Validate and save image
  FS-->>API: Image path
  API->>AI: inspect_image(path, type)
  AI->>CNN: predict(path)
  CNN-->>AI: Product, condition, confidence, decision
  AI-->>API: Inspection result
  API->>DB: Insert inspection
  API-->>UI: Serialized result
  UI-->>Employee: Display quality result
```

## 12.7 MongoDB Relationship Diagram

```mermaid
erDiagram
  WAREHOUSES ||--o{ USERS : employs
  WAREHOUSES ||--o{ INSPECTIONS : contains
  USERS ||--o{ INSPECTIONS : performs
  INSPECTIONS o|--o| ORDERS : optionally_linked
  ORDERS ||--o| PACKING_RECORDS : has
  ORDERS ||--o| DISPATCHES : has
  RIDERS ||--o{ DISPATCHES : receives
  DISPATCHES ||--o{ DELIVERY_TRACKING : logs
  DISPATCHES ||--o{ TEMPERATURE_READINGS : logs
  DISPATCHES ||--o{ TRANSIT_EVENTS : logs
  WAREHOUSES ||--o{ ALERTS : owns
  ORDERS ||--o| CUSTOMER_FEEDBACK : receives
```

## 12.8 Authentication Workflow

```mermaid
sequenceDiagram
  actor User
  participant UI as Login Page
  participant API as FastAPI
  participant DB as MongoDB
  participant JWT as HS256 JWT

  User->>UI: Warehouse ID, employee ID, password
  UI->>API: POST /api/auth/login
  API->>DB: Find active user and warehouse
  API->>API: Verify warehouse membership and bcrypt hash
  API->>JWT: Encode employee subject with 8-hour expiry
  JWT-->>API: Signed token
  API-->>UI: Access token and serialized user
  UI->>UI: Store token/user in localStorage
  UI->>API: Bearer request
  API->>JWT: Decode and validate HS256
  API->>DB: Find active user and warehouse
  API-->>UI: Authorized response or 401/403
```

## 12.9 AI Image Inspection Workflow

```mermaid
flowchart TD
  I[Uploaded Image] --> V[Content and format validation]
  V -->|Single| C[224x224 RGB conversion]
  C --> N[Scale pixels to 0-1]
  N --> CNN[Six-Output CNN]
  CNN --> S[Softmax probabilities]
  S --> D1{Predicted confidence}
  D1 -->|Below review threshold| R[REVIEW]
  D1 -->|Fresh and accepts| A[ACCEPT]
  D1 -->|Rotten| X[REJECT]
  V -->|Box| Y[YOLO 640]
  Y --> CARD{Cardboard class exists}
  CARD -->|No| RR[REVIEW with limitation]
  CARD -->|Yes| DET[Filter 50 percent detections]
  DET --> RR
```

## 12.10 Deployment Architecture

```mermaid
flowchart LR
  DEV[Developer] -->|npm run dev/build| WEB[Next.js Frontend]
  WEB -->|NEXT_PUBLIC_API_URL| API[FastAPI Container]
  API -->|MONGODB_URI| DB[(MongoDB 7 Container)]
  API -->|Read-only mount| MODELS[/Model Checkpoints/]
  API -->|Bind mount| UPLOADS[/Uploads/]
  COMPOSE[Docker Compose] --> API
  COMPOSE --> DB
```

This deployment diagram reflects configured Docker components, not a verified cloud deployment.

---

# 13. Feature Implementation Status

| Feature | Description | Frontend Evidence | Backend Evidence | Database/AI | Status |
|---|---|---|---|---|---|
| Login | Warehouse credential login | Login page | Auth route, JWT, bcrypt | MongoDB users/warehouses | Fully implemented |
| Registration | Create account | Register page | No verified auth registration route | No verified operation | Static/Not implemented |
| JWT | Token authentication | localStorage + bearer client | HS256 8-hour JWT | Current-user lookup | Fully implemented |
| Forgot password | Recovery instructions | Forgot-password page | No recovery endpoint | None | Mock/UI only |
| Dashboard | Warehouse metrics | DashboardHome | Analytics dashboard | MongoDB persisted records | Fully/partially verified |
| Produce image upload | File selection and preview | Inspect page | Multipart and image service | Upload directory | Fully implemented |
| Image validation | MIME/size/content validation | Client checks | Pillow format and size validation | None | Fully implemented |
| Single produce AI | Fresh/rotten classification | Inspect result UI | CNN + thresholds | CNN checkpoint | Implemented; runtime load not verified |
| Box AI | Cardboard detection | Box mode | YOLO | Cardboard result; checkpoint uncertain | Partially implemented |
| Visible defect detection | Defect labels | Defect list | Rotten label only | No segmentation | Partially implemented |
| Internal defect detection | NIR/hyperspectral | Warning text | None | None | Not implemented |
| Quality score | 0–100 score | Inspect and history | Confidence-derived | Inspection document | Partially/fully implemented in source |
| Accept/Review/Reject | Decision lifecycle | Result badges | Threshold and override logic | Inspection/order updates | Implemented |
| Inspection history | Search and table | History page | List API | MongoDB inspections | Fully implemented |
| Inventory | Add/list/search batches | Inventory page | CRUD API | MongoDB inventory | Implemented |
| Analytics | Inspection/delivery/temperature views | Analytics consoles | Analytics APIs | MongoDB aggregation | Implemented |
| Reports | Summary and CSV | Report console | Report APIs | MongoDB | Implemented |
| Orders | Create/list and tracking | Orders console | Workflow API | MongoDB orders | Implemented |
| Packing | Checklist/status updates | Packing console | Packing API | Packing collection | Implemented |
| Riders | CRUD/performance | Rider console | Rider APIs | MongoDB riders | Implemented |
| Dispatch | Eligibility and lifecycle | Delivery/order consoles | Dispatch API | MongoDB dispatches | Implemented |
| Delivery tracking | Location and status history | Deliveries/telemetry | Location/history APIs | Delivery tracking | Implemented for stored/demo/API records |
| Live GPS | Real GPS provider | UI can submit records | Source validation/token support | Location collection | Not verified/configuration required |
| Temperature monitoring | Readings and alerts | Telemetry/thresholds | Reading APIs/rules | Temperature collection | Implemented for submitted readings |
| Physical device readings | Trusted device sensor | Demo/DEMO UI | Device token support | Temperature/transit collections | Configuration/hardware required |
| Transit acceleration/tilt | Event submission | Demo simulation | Rule-derived event handling | Transit event collection | Implemented for submitted/demo events, not hardware |
| Alerts | View/acknowledge/resolve | Alert UI | Alert APIs | MongoDB alerts | Implemented |
| Customer tracking | Tracking projection | `/track` page | Public tracking routes | Orders and tracking ID | Implemented |
| Customer feedback | One feedback per delivered order | Tracking console | Feedback API | MongoDB feedback | Implemented |
| MongoDB integration | Persistent lifecycle | API clients | PyMongo | MongoDB | Implemented in source/runtime unverified |
| Deployment | Docker stack | Next build | Docker Compose/Dockerfile | MongoDB volume | Partially implemented |

---

# 14. University Report Mapping

## Chapter 1: Introduction

Use:

- Project overview.
- Problem statement.
- Motivation.
- Objectives.
- Existing manual produce inspection context.
- Actual proposed system and implementation status.
- Similar applications only from cited external sources; do not make unsupported comparisons.
- Organization of report.

## Chapter 2: Software Requirement Analysis

Use:

- Functional requirements verified in this audit.
- Non-functional requirements: authentication, role boundaries, file validation, database persistence, CORS, response errors.
- Hardware: standard warehouse workstation/mobile, image upload device; optional IoT/GPS hardware is not implemented.
- Software: Next.js, React, TypeScript, FastAPI, MongoDB, PyTorch, Ultralytics.

Recommended use cases:

- Login
- Upload image
- Inspect produce
- Override review
- Add inventory
- Create order
- Pack order
- Dispatch order
- Add temperature/event record
- Resolve alert
- Track order

## Chapter 3: Software Design

Use the architecture, DFD, use case, class, sequence, ERD, authentication, AI, and deployment diagrams in this document.

## Chapter 4: Implementation and User Interface

Show verified screenshots:

- Landing page.
- Login.
- Dashboard.
- Inspect page.
- Inspection result.
- History.
- Inventory.
- Analytics.
- Reports.
- Orders.
- Packing.
- Riders.
- Deliveries.
- Telemetry with DEMO label.
- Alerts.
- Customer tracking.
- FastAPI `/docs`.

Describe code by exact source files and components:

- `FreshGuardShell`
- `LoginPage`
- `InspectPage`
- `FruitFreshnessCNN`
- `ModelManager`
- `validate_and_save`
- `inspect_image`
- `get_current_user`

## Chapter 5: Software Testing

Include:

- Backend pytest methodology.
- Frontend/in-memory test methodology.
- Production build validation.
- Test table.
- Limitations and recommended test expansion.

Do not claim real AI accuracy or live MongoDB integration unless evidence is obtained and recorded.

## Chapter 6: Conclusion

Conclude with:

- What was implemented.
- What was tested.
- What remains unverified or requires hardware/cloud/data.

## Chapter 7: Summary

Summarize the same implementation status without adding unsupported achievements.

## Additional Report Material

- Declaration: authorship and academic statement.
- Certificate: provided by GLA University format.
- Acknowledgement: student's personal text.
- Abstract: 250–300 words based on verified summary.
- References: official Next.js, React, FastAPI, MongoDB, PyTorch, Ultralytics, Docker documentation.
- API appendix: endpoints in this audit.
- Abbreviations: API, ASGI, JWT, CORS, CNN, YOLO, CRUD, DFD, ERD, Uvicorn.

---

# 15. Screenshot and Evidence Checklist

| Screenshot | What It Proves | Report Chapter |
|---|---|---|
| Repository root folder in VS Code | Project organization | 1, 3, 4 |
| Root `package.json` | Next/React versions and scripts | 2, 4 |
| Backend `requirements.txt` | Backend dependency set | 2, 4 |
| Landing page | Public application entry | 4 |
| Login page | Authentication UI | 4 |
| Successful login | Live credential and JWT flow | 4, 5 |
| Dashboard | Persisted metrics or data availability | 4, 5 |
| Inspect upload page | File selection UI | 4 |
| Inspection result | Live decision/result fields | 4, 5 |
| Inspection history | Persistence | 4, 5 |
| Inventory | CRUD UI | 4 |
| Analytics | Persisted/aggregated views | 4 |
| Reports export | CSV functionality | 4, 5 |
| FastAPI `/docs` | Live endpoint documentation | 4, API appendix |
| API request/response | Bearer and multipart behavior | 5 |
| MongoDB database view | Real collections/data | 3, 4, 5 |
| Model startup log | Real checkpoint load status | 4, 5 |
| CNN prediction output | Real classification result | 4, 5 |
| YOLO limitation output | Cardboard-class limitation | 4, 5 |
| Docker Compose running | Containers and ports | 4, 5 |
| Telemetry DEMO page | Explicitly labeled simulation | 4, 5 |
| Test terminal | Executed pytest/npm test/build | 5 |
| Relevant source files | Architecture evidence | 3, 4 |

Do not create fake screenshots or fabricate terminal output.

---

# 16. Known Technical Issues and Limitations

## 16.1 AI

- Real CNN and YOLO checkpoint loading was not verified at runtime.
- `cardboard_best_model.pt` identity and cardboard classes are not verified.
- `yolov8n.pt` is a general COCO model and does not contain a verified cardboard class.
- No original training script or metrics accompany the CNN checkpoint.
- CNN preprocessing metadata is not verified against training.
- No real visible-defect segmentation model or internal-defect model is present.
- No model accuracy, precision, recall, F1, or dataset size should be cited.

## 16.2 Frontend

- Separate in-memory store and Next.js API routes coexist with the FastAPI backend.
- Forgot-password is not connected to an API.
- Registration is not a verified backend workflow.
- Some settings/profile/team/security screens may be static or not persist changes.
- The login Remember Me control is not implemented as distinct session behavior.
- The login page forgot-password text is not linked to `/forgot-password` in the inspected source.
- `FreshGuardShell` role restrictions are UI behavior; backend checks provide the real authorization boundary.

## 16.3 Backend

- Startup uses deprecated `@app.on_event('startup')`.
- Starlette/FastAPI test and startup deprecation warnings should be addressed.
- Model startup requires both checkpoint files.
- Database availability is not startup-checked beyond normal route operation.
- Runtime startup may fail if model paths or weight arrays are incompatible.
- `passlib/bcrypt` compatibility may require pinning for a different deployment environment.

## 16.4 Testing

- Backend tests use mocked databases and model loading.
- Frontend tests use an in-memory store and fallback inspector.
- Live end-to-end tests are missing.
- Browser/UI tests are missing.
- Real model tests are missing.

## 16.5 Deployment

- No dedicated Vercel configuration was found.
- Cloud deployment was not verified.
- MongoDB data migration/backup configuration was not implemented.
- Telemetry hardware and provider integration require external configuration.
- Model size should be considered in deployment storage and image build limits.

---

# A. Verified Project Summary

FreshGuard AI currently contains a Next.js frontend and FastAPI backend. It supports warehouse login with JWT/bcrypt, role-aware UI/backend restrictions, JWT-protected APIs, multipart image upload, image validation, a configured six-output fruit CNN, a YOLO route for cardboard detection, MongoDB-backed inspection and inventory records, and a warehouse order lifecycle.

The dashboard and history consume backend API data. Orders, packing, riders, dispatches, delivery tracking records, temperature readings, transit events, alerts, analytics, report exports, and customer tracking have source implementations and MongoDB collections.

The project also contains separate frontend demo/store and fallback inspection code. Those components are useful for testing and demonstrations but must not be presented as direct evidence of live MongoDB or live AI behavior.

---

# B. Incomplete Features

1. Forgot-password backend and email dispatch.
2. Verified registration backend.
3. Live CNN checkpoint validation.
4. Verified cardboard-trained YOLO model.
5. Visible surface-defect segmentation.
6. Internal produce-defect detection.
7. Live GPS/provider integration.
8. Physical IoT sensor integration.
9. Cloud deployment verification.
10. Browser/end-to-end test automation.
11. Real MongoDB integration test execution.
12. Model accuracy and training metrics.
13. Complete persistence verification for several static settings/profile/team pages.
14. Vercel or other frontend deployment configuration evidence.

---

# C. Technical Issues

- FastAPI startup uses deprecated `on_event`.
- Starlette TestClient emits an `httpx2` deprecation warning.
- The backend virtual environment executed with Python 3.14 while Docker declares Python 3.11.
- Default/development JWT secret must be replaced in production.
- Demo credentials and seed accounts must not be deployed unchanged.
- Backend model startup requires a missing-in-code or externally mounted checkpoint path to exist.
- Cardboard service has no verified cardboard-trained checkpoint in the supplied configuration.
- Frontend and backend include multiple stores/API surfaces, creating integration ambiguity.
- The login Remember Me option and forgot-password text are not fully implemented.
- File cleanup should be checked for every post-upload database failure or concurrency race.

---

# D. Information Still Required

The following cannot be determined accurately from source code:

1. Original training dataset and number of samples.
2. CNN training epochs, optimizer, learning rate, and augmentation pipeline.
3. CNN accuracy, precision, recall, F1, confusion matrix, or validation data.
4. Cardboard dataset and fine-tuning history.
5. Whether `cardboard_best_model.pt` is a valid trained checkpoint.
6. Whether the actual `.pt` CNN checkpoint loads correctly on a live startup.
7. MongoDB deployment status and actual database name in production.
8. Frontend cloud deployment URL.
9. Backend production deployment URL.
10. Real GPS/telemetry providers.
11. Which Next.js API routes are intended to remain in the final architecture.
12. GLA report template, page margins, and required declaration/certificate format.
13. Student roll number, guide name, department, and submission date.
14. Academic project group details.

---

# E. Report Preparation Notes

For a 50–60-page report:

- Use 8–10 pages for Chapters 1–2.
- Use 10–12 pages for Chapter 3 design and diagrams.
- Use 15–20 pages for Chapter 4 implementation and UI.
- Use 5–7 pages for testing and limitations.
- Use 2–3 pages for conclusion and summary.
- Keep declarations, certificate, acknowledgement, abstract, references, and appendices outside the 50–60-page technical estimate if required by the university.
- Do not inflate AI/model contribution without runtime and metrics evidence.
- Present the in-memory store and Next.js API routes as demo or secondary surfaces.
- Present the telemetry module as DEMO/simulation unless real hardware/provider evidence is available.
- Include at least one clearly labeled diagram for actual implementation and one future enhancement diagram if needed.
- Cite source files beside every feature claim.
- State test results exactly:
  - 26 backend pytest tests passed.
  - 9 suites or 27? The frontend script announces ALL 9 TEST SUITES PASSED; do not translate that into 9 individual tests.
  - Next.js build succeeded.
