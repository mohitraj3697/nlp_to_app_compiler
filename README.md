# AI Software Compiler

I built this because I wanted to see if you could treat software generation like compilation — not just throw a prompt at an LLM and hope for the best, but actually run it through stages, validate the output, and repair it when it breaks.

You give it a plain English description of an app. It figures out what you want, designs the architecture, generates the full schema, and validates everything before handing it back. If the output is broken, it fixes it automatically — not by retrying blindly, but by feeding the exact errors back to the model.

---

## How to run it

You need two terminals.

**Terminal 1 — start the backend:**
```bash
uvicorn api:app --reload
```

**Terminal 2 — start the frontend:**
```bash
cd frontend
npm install
npm run dev
```

Then open `http://localhost:5173`.

Make sure your `.env` file has this:
```
GROQ_API_KEY=your_key_here
```

**Install dependencies if you haven't:**
```bash
pip install langgraph langchain-groq fastapi uvicorn python-dotenv pydantic
```

---

## What's in the repo

```
internship/
├── main.py       # the actual pipeline — this is where all the logic lives
├── api.py        # thin FastAPI wrapper so the frontend can call the pipeline
├── .env          # your Groq key goes here
├── README.md     # this file
└── frontend/
    └── src/
        ├── App.jsx      # the React UI
        └── index.css    # styling
```

---

## How the pipeline works

I designed this the same way you'd design a compiler. Each stage does one thing, produces a typed output, and hands it off to the next stage. Nothing skips ahead.

```
User Prompt
    │
    ▼
Stage 1 — Intent Extraction
    Reads the raw prompt and figures out what the user is actually asking for.
    Outputs: { features, roles, pages }
    │
    ▼
Stage 2 — System Design
    Takes the intent and maps it to a concrete architecture.
    Outputs: { entities, relationships, roles }
    │
    ▼
Stage 3 — Schema Generation
    Builds the full application config from the architecture.
    Outputs: { ui, api, database, auth }
    │
    ▼
Stage 4 — Validation + Repair Loop
    Checks the schema against a strict contract (Pydantic).
    If something's wrong → sends the exact errors back to the model for repair.
    If it passes → done.
    │
    ▼
Final Output
```

The key thing about stage 4 is that it's not a retry. It tells the model exactly what's broken and asks it to fix just that. This keeps it fast and avoids blowing up your token budget on full regenerations.

---

## The stages in detail

### Stage 1 — figuring out what the user wants

The prompt goes in raw. This stage's only job is to parse it into something structured so the next stage has clean input to work with.

Output looks like this:
```json
{
  "features": ["login", "contacts", "dashboard"],
  "roles": ["admin", "user"],
  "pages": ["login", "dashboard", "contacts"]
}
```

### Stage 2 — designing the system

Now we take those features and actually think about the architecture. What are the entities? How do they relate to each other? Who can do what?

```json
{
  "entities": ["User", "Contact", "Deal"],
  "relationships": [
    { "from": "User", "to": "Contact", "type": "has_many" }
  ],
  "roles": {
    "admin": ["read", "write", "delete"],
    "user": ["read"]
  }
}
```

### Stage 3 — generating the schema

This is where it all comes together. Takes the architecture and produces the actual config that describes the full application.

```json
{
  "ui": { "pages": [...], "components": [...] },
  "api": { "endpoints": [...] },
  "database": { "tables": [...] },
  "auth": { "strategy": "jwt", "roles": [...] }
}
```

### Stage 4 — making sure it's actually valid

This one's the most important part. The output gets validated against a Pydantic model:

```python
class AppSchema(BaseModel):
    ui: dict
    api: dict
    database: dict
    auth: dict
```

If validation fails, we don't just retry. We take the exact error message and send it back to the model along with the broken schema, and ask it to fix only what's wrong. Then we validate again. This loop runs until it passes.

---

## State that flows through the graph

Every stage reads from and writes to the same `AppState` object:

```python
class AppState(TypedDict):
    user_input: str    # the original prompt
    intent: dict       # what stage 1 produced
    design: dict       # what stage 2 produced
    schema: dict       # what stage 3 produced
    validated: bool    # did stage 4 pass?
    errors: str        # if not, what went wrong?
```

LangGraph manages the routing between nodes and handles the conditional logic for the repair loop.

---

## LLM setup

- Provider: Groq
- Model: `openai/gpt-oss-20b`
- Temperature: `0.5`

One thing I added early on: a `clean_json_output()` function that strips markdown fences from LLM responses. Models love to wrap JSON in ` ```json ``` ` blocks even when you tell them not to, and that breaks `json.loads()`. Stripping it out before parsing saved a lot of headaches.

---

## The API

`api.py` is just a thin wrapper. It loads the pipeline from `main.py`, exposes one endpoint, and handles CORS so the React frontend can talk to it.

**POST /api/generate**

Request:
```json
{ "prompt": "Build a CRM with login and dashboard" }
```

Response:
```json
{
  "success": true,
  "intent": { ... },
  "design": { ... },
  "schema": { "ui": {}, "api": {}, "database": {}, "auth": {} },
  "errors": ""
}
```

---

## The frontend

React app built with Vite. Sends prompts to the API and shows the results in four views:

- **Full Output** — everything combined: pipeline summary + all three stages in one JSON blob
- **Final Schema** — just the validated `ui / api / database / auth` config
- **System Design** — entities, relationships, roles
- **Intent Extraction** — features, roles, pages parsed from the raw prompt

There's a Copy JSON button on each tab so you can grab any view easily.

---

## Things I handled intentionally

| Problem | How I dealt with it |
|---|---|
| LLMs wrapping JSON in markdown | Strip the fences before parsing |
| Missing or wrong fields in output | Pydantic catches exactly what's broken |
| Blind retry wasting tokens | Pass the error back — fix only what failed |
| Inconsistent output across runs | Structured prompts + explicit JSON format in every call |
| API key not loading | `load_dotenv()` at the top of `api.py` reads `.env` automatically |
