# Databricks notebook source

# MAGIC %md
# MAGIC # Session 2: Deploy Your Agent with Unity Catalog, MLflow & Genie
# MAGIC
# MAGIC In Session 1, you built an AI travel agent that runs **inside a notebook** with hardcoded data.
# MAGIC That's great for prototyping, but in the real world:
# MAGIC
# MAGIC - Data lives in **databases**, not Python dictionaries
# MAGIC - Models are **tracked and versioned**, not lost when you close the notebook
# MAGIC - Agents are **deployed as APIs**, accessible from anywhere
# MAGIC
# MAGIC Today you'll learn the **Databricks platform** by doing:
# MAGIC
# MAGIC ```
# MAGIC Part 1: Unity Catalog          → Store & query real data in tables
# MAGIC Part 2: Build tools on UC      → Agent reads from tables, not dictionaries
# MAGIC Part 3: MLflow                 → Track, version, and register your agent
# MAGIC Part 4: Deploy as API          → Make your agent callable from anywhere
# MAGIC Part 5: Multi-Agent system     → Make agents talk to each other
# MAGIC Bonus:  Genie                  → Let anyone ask questions in plain English
# MAGIC ```
# MAGIC
# MAGIC > **Before you start:**
# MAGIC > 1. Attach **Serverless** compute (top-right → Connect → Serverless)
# MAGIC > 2. Make sure you ran the **`setup_unity_catalog`** notebook first!

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Part 1: Unity Catalog — Your Data, Organized and Governed
# MAGIC
# MAGIC ## What is Unity Catalog?
# MAGIC
# MAGIC Imagine you have data everywhere — CSV files on your laptop, spreadsheets shared by email,
# MAGIC databases nobody remembers the password for. **Unity Catalog** solves this mess.
# MAGIC
# MAGIC It's Databricks' **central data governance layer** — a single place to organize, secure,
# MAGIC and discover ALL your data assets (tables, files, ML models, and more).
# MAGIC
# MAGIC ### The hierarchy
# MAGIC
# MAGIC ```
# MAGIC Unity Catalog (the "filing cabinet")
# MAGIC └── Catalog (top-level container)           → e.g., "main"
# MAGIC     └── Schema (a group of related tables)   → e.g., "morocco_travel"
# MAGIC         └── Table (structured data)           → e.g., "hotels"
# MAGIC             └── Rows & Columns                → actual data
# MAGIC ```
# MAGIC
# MAGIC Think of it like a file system:
# MAGIC - **Catalog** = drive (C:, D:, or /home)
# MAGIC - **Schema** = folder
# MAGIC - **Table** = file
# MAGIC
# MAGIC ### Why does this matter?
# MAGIC
# MAGIC | Without Unity Catalog | With Unity Catalog |
# MAGIC |----------------------|-------------------|
# MAGIC | "Where's that data?" | Everything in one searchable catalog |
# MAGIC | "Who can see this?" | Fine-grained permissions on every table |
# MAGIC | "What changed?" | Full audit log — who read/wrote what, when |
# MAGIC | "Is this data fresh?" | Lineage tracking shows where data comes from |
# MAGIC | "How do I share this?" | Grant access with SQL commands |
# MAGIC
# MAGIC **In Session 1**, our agent used Python dictionaries — data lived only in the notebook.
# MAGIC **In Session 2**, the agent queries Unity Catalog tables — data is persistent, shared, and governed.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Let's explore the data the setup script created
# MAGIC
# MAGIC The `setup_unity_catalog` notebook created 6 tables. Let's look at them:

# COMMAND ----------

# ✏️ EDIT THESE if you used different values in the setup script
CATALOG = "main"
SCHEMA = "morocco_travel"

spark.sql(f"USE CATALOG {CATALOG}")
spark.sql(f"USE SCHEMA {SCHEMA}")

# Show all tables in our schema
tables = spark.sql("SHOW TABLES").collect()
print(f"📊 Tables in {CATALOG}.{SCHEMA}:\n")
for t in tables:
    count = spark.sql(f"SELECT COUNT(*) FROM {t.tableName}").collect()[0][0]
    print(f"  📋 {t.tableName:<20} → {count} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Querying with SQL
# MAGIC
# MAGIC You can query Unity Catalog tables with standard SQL — the same SQL you'd use anywhere.
# MAGIC
# MAGIC In Databricks notebooks, use `%sql` to run SQL directly, or `spark.sql()` in Python:

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Find budget hotels in Marrakech sorted by rating
# MAGIC SELECT name, type, price_dh, rating, highlights
# MAGIC FROM hotels
# MAGIC WHERE city = 'marrakech' AND price_dh < 700
# MAGIC ORDER BY rating DESC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- What free activities are available across all cities?
# MAGIC SELECT city, name, duration, description
# MAGIC FROM activities
# MAGIC WHERE price_dh = 0
# MAGIC ORDER BY city, name

# COMMAND ----------

# MAGIC %sql
# MAGIC -- How do I get from Marrakech to other cities?
# MAGIC SELECT to_city, mode, duration, price_dh, tips
# MAGIC FROM transport
# MAGIC WHERE from_city = 'marrakech'
# MAGIC ORDER BY price_dh

# COMMAND ----------

# MAGIC %md
# MAGIC **Notice how powerful this is:**
# MAGIC - SQL is readable by anyone — data analysts, engineers, product managers
# MAGIC - The data is always up-to-date (no copy-paste from dictionaries)
# MAGIC - You can filter, sort, join, aggregate — anything SQL can do
# MAGIC
# MAGIC Now let's make our **AI agent** use these tables.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Part 2: Build Agent Tools on Unity Catalog
# MAGIC
# MAGIC In Session 1, our tools read from Python dictionaries.
# MAGIC Now they'll read from Unity Catalog tables using **Spark SQL**.
# MAGIC
# MAGIC Same concept, production-grade data source.

# COMMAND ----------

# MAGIC %pip install openai mlflow
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# Run this once — connect to the AI model + set up Unity Catalog
from openai import OpenAI
import json, os, requests, time

CATALOG = "main"
SCHEMA = "morocco_travel"
spark.sql(f"USE CATALOG {CATALOG}")
spark.sql(f"USE SCHEMA {SCHEMA}")

DATABRICKS_TOKEN = os.environ.get(
    "DATABRICKS_TOKEN",
    dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()
)
DATABRICKS_HOST = os.environ.get(
    "DATABRICKS_HOST",
    dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiUrl().get()
)

client = OpenAI(
    api_key=DATABRICKS_TOKEN,
    base_url=DATABRICKS_HOST + "/serving-endpoints"
)

MODEL = "databricks-meta-llama-3-3-70b-instruct"
print("✅ Connected to AI model + Unity Catalog!")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Tool functions — now powered by Unity Catalog
# MAGIC
# MAGIC Each tool runs a SQL query against our Unity Catalog tables.
# MAGIC Compare this to Session 1 where we did `MOROCCO_DATA["hotels"].get(city, [])`.

# COMMAND ----------

# Coordinates for weather API (this stays in Python — it's config, not data)
CITY_COORDS = {
    "marrakech": (31.63, -8.01), "fes": (34.03, -4.98),
    "chefchaouen": (35.17, -5.26), "essaouira": (31.51, -9.77),
    "merzouga": (31.08, -4.01), "tangier": (35.77, -5.80),
    "casablanca": (33.57, -7.59), "rabat": (34.02, -6.83),
}

def get_weather(city: str) -> str:
    """Get LIVE weather from the Open-Meteo API (free, no key needed)."""
    city = city.lower().strip()
    coords = CITY_COORDS.get(city)
    if not coords:
        return json.dumps({"error": f"No weather data for {city}. Available: {list(CITY_COORDS.keys())}"})
    lat, lon = coords
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,wind_speed_10m,weather_code&timezone=Africa/Casablanca"
    try:
        data = requests.get(url, timeout=10).json().get("current", {})
        weather_codes = {0: "Clear ☀️", 1: "Mostly clear 🌤️", 2: "Partly cloudy ⛅", 3: "Overcast ☁️", 45: "Foggy 🌫️", 61: "Rain 🌧️"}
        return json.dumps({
            "city": city,
            "temperature_c": data.get("temperature_2m"),
            "wind_kmh": data.get("wind_speed_10m"),
            "condition": weather_codes.get(data.get("weather_code", -1), "Unknown")
        })
    except Exception as e:
        return json.dumps({"error": str(e)})


def search_hotels(city: str, max_price: int = 99999) -> str:
    """Search hotels from Unity Catalog — real database query!"""
    rows = spark.sql(f"""
        SELECT name, price_dh, rating, type, neighborhood, highlights
        FROM hotels
        WHERE city = '{city.lower().strip()}'
          AND price_dh <= {max_price}
        ORDER BY rating DESC
    """).collect()
    if not rows:
        return json.dumps({"message": f"No hotels in {city} under {max_price} DH"})
    return json.dumps([row.asDict() for row in rows], indent=2)


def search_restaurants(city: str) -> str:
    """Find restaurants from Unity Catalog."""
    rows = spark.sql(f"""
        SELECT name, cuisine, specialty, price_range, rating, vibe
        FROM restaurants
        WHERE city = '{city.lower().strip()}'
        ORDER BY rating DESC
    """).collect()
    if not rows:
        return json.dumps({"message": f"No restaurants found in {city}"})
    return json.dumps([row.asDict() for row in rows], indent=2)


def get_activities(city: str, category: str = None) -> str:
    """Get activities from Unity Catalog, optionally filtered by category."""
    query = f"SELECT name, price_dh, duration, category, description FROM activities WHERE city = '{city.lower().strip()}'"
    if category:
        query += f" AND category = '{category.lower().strip()}'"
    query += " ORDER BY price_dh"
    rows = spark.sql(query).collect()
    if not rows:
        return json.dumps({"message": f"No activities found in {city}"})
    return json.dumps([row.asDict() for row in rows], indent=2)


def get_transport(from_city: str, to_city: str) -> str:
    """Find transport options between two cities from Unity Catalog."""
    rows = spark.sql(f"""
        SELECT mode, duration, price_dh, frequency, tips
        FROM transport
        WHERE from_city = '{from_city.lower().strip()}'
          AND to_city = '{to_city.lower().strip()}'
        ORDER BY price_dh
    """).collect()
    if not rows:
        return json.dumps({"message": f"No transport info from {from_city} to {to_city}"})
    return json.dumps([row.asDict() for row in rows], indent=2)


def get_travel_tips(category: str = None) -> str:
    """Get practical travel tips from Unity Catalog."""
    query = "SELECT category, tip, importance FROM travel_tips"
    if category:
        query += f" WHERE category = '{category.lower().strip()}'"
    query += " ORDER BY importance"
    rows = spark.sql(query).collect()
    return json.dumps([row.asDict() for row in rows], indent=2)


# Quick test
print("🏨 Hotels in Fes (from Unity Catalog):")
print(search_hotels("fes", 500))
print("\n🚌 Transport Marrakech → Fes:")
print(get_transport("marrakech", "fes"))

# COMMAND ----------

# MAGIC %md
# MAGIC **The tools now query Unity Catalog!** Compare:
# MAGIC
# MAGIC | Session 1 (dictionary) | Session 2 (Unity Catalog) |
# MAGIC |----------------------|--------------------------|
# MAGIC | `MOROCCO_DATA["hotels"].get(city, [])` | `SELECT * FROM hotels WHERE city = ...` |
# MAGIC | Data hardcoded in the notebook | Data stored in a governed table |
# MAGIC | 3 cities, ~10 hotels | 7 cities, 24 hotels + transport, festivals, tips |
# MAGIC | Only you can see it | Anyone with permission can query it |

# COMMAND ----------

# MAGIC %md
# MAGIC ### Register tools with the LLM

# COMMAND ----------

tools = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Get current live weather for a Moroccan city. Use when asked about weather, packing, or what to wear.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name (marrakech, fes, chefchaouen, essaouira, merzouga, tangier, casablanca, rabat)"}
        }, "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "search_hotels",
        "description": "Search hotels in a Moroccan city from the database. Can filter by max price.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name"},
            "max_price": {"type": "integer", "description": "Maximum price per night in DH (optional)"}
        }, "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "search_restaurants",
        "description": "Find recommended restaurants in a Moroccan city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name"}
        }, "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "get_activities",
        "description": "Get activities and things to do in a city. Can filter by category: culture, adventure, food, nature, history, wellness, shopping, craft.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name"},
            "category": {"type": "string", "description": "Activity category (optional)"}
        }, "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "get_transport",
        "description": "Find how to travel between two Moroccan cities — train, bus, taxi options with prices and duration.",
        "parameters": {"type": "object", "properties": {
            "from_city": {"type": "string", "description": "Departure city"},
            "to_city": {"type": "string", "description": "Destination city"}
        }, "required": ["from_city", "to_city"]}}},
    {"type": "function", "function": {
        "name": "get_travel_tips",
        "description": "Get practical travel tips about Morocco. Categories: money, safety, culture, food, transport, language.",
        "parameters": {"type": "object", "properties": {
            "category": {"type": "string", "description": "Tip category (optional — omit for all tips)"}
        }, "required": []}}},
]

SYSTEM_PROMPT = """You are Yassine, a friendly and knowledgeable Moroccan travel guide born in Fes.
You have access to tools that query a REAL database of hotels, restaurants, activities, transport,
and practical tips — plus LIVE weather data.
ALWAYS use your tools to look up real information — never guess prices, ratings, or schedules.
When someone asks about a trip, proactively check weather and suggest transport options.
You have data for: Marrakech, Fes, Chefchaouen, Essaouira, Merzouga, Tangier, Casablanca, Rabat.
Give insider tips alongside the data. Keep answers concise and helpful."""

tool_map = {
    "get_weather": get_weather,
    "search_hotels": search_hotels,
    "search_restaurants": search_restaurants,
    "get_activities": get_activities,
    "get_transport": get_transport,
    "get_travel_tips": get_travel_tips,
}

print(f"✅ {len(tools)} tools registered: {[t['function']['name'] for t in tools]}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### The agent function (same pattern as Session 1, more tools)

# COMMAND ----------

def travel_agent(user_message: str) -> str:
    """Our travel agent: LLM + system prompt + Unity Catalog tools."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]

    for _ in range(5):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, max_tokens=700
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content

        messages.append(msg)
        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)
            print(f"  🔧 Agent calls: {name}({args})")
            result = tool_map[name](**args)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    return "Agent couldn't finish in 5 steps."

print("✅ Travel agent ready — powered by Unity Catalog!")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Try it! The agent now queries real tables

# COMMAND ----------

# This will query the hotels AND activities tables in Unity Catalog
print(travel_agent("I want to spend 3 days in Marrakech on a budget. Where to stay, eat, and what to do?"))

# COMMAND ----------

# This will query the transport table — a NEW capability!
print(travel_agent("How do I get from Marrakech to Chefchaouen? What's the cheapest option?"))

# COMMAND ----------

# This will use the travel_tips table — another new tool!
print(travel_agent("I'm visiting Morocco for the first time. What should I know about money and safety?"))

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Part 3: MLflow — Track, Version, and Register Your Agent
# MAGIC
# MAGIC ## What is MLflow?
# MAGIC
# MAGIC **MLflow** is an open-source platform for managing the machine learning lifecycle.
# MAGIC On Databricks, it's deeply integrated and handles:
# MAGIC
# MAGIC ```
# MAGIC ┌────────────────────────────────────────────────────────────┐
# MAGIC │                        MLflow                              │
# MAGIC │                                                            │
# MAGIC │  📝 Tracking        📦 Models         🚀 Serving          │
# MAGIC │  Log experiments    Package code       Deploy as API       │
# MAGIC │  Compare runs       Version models     Auto-scale          │
# MAGIC │  Track metrics      Register in UC     Monitor health      │
# MAGIC └────────────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Why MLflow for AI agents?
# MAGIC
# MAGIC | Without MLflow | With MLflow |
# MAGIC |---------------|------------|
# MAGIC | "Which version of the agent was deployed last week?" | Every version is logged with a timestamp |
# MAGIC | "What changed between v1 and v2?" | Compare runs side-by-side |
# MAGIC | "The agent broke — can we roll back?" | Instantly redeploy any previous version |
# MAGIC | "How do I deploy this?" | One command to register → one click to serve |
# MAGIC
# MAGIC Think of MLflow as **Git for your AI models** — it tracks every version so you never lose your work.
# MAGIC
# MAGIC ### How MLflow + Unity Catalog work together
# MAGIC
# MAGIC ```
# MAGIC 1. You build an agent (Python code)
# MAGIC 2. MLflow logs it (saves a snapshot)
# MAGIC 3. MLflow registers it in Unity Catalog (like publishing a package)
# MAGIC 4. Databricks Model Serving deploys it (turns it into an API)
# MAGIC ```
# MAGIC
# MAGIC The model is now a **governed asset in Unity Catalog** — with permissions, lineage, and versioning.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Package the agent as an MLflow model
# MAGIC
# MAGIC To deploy, we wrap our agent in a Python class with a `predict()` method.
# MAGIC This is the standard interface MLflow expects.

# COMMAND ----------

import mlflow

class TravelAgentModel(mlflow.pyfunc.PythonModel):
    """
    Our travel agent, packaged for deployment.
    MLflow calls predict() when a request arrives at the endpoint.

    Note: In this deployed version, tools use the Databricks SQL Connector
    instead of spark.sql() because endpoints don't have a Spark session.
    """

    def load_context(self, context):
        """Called ONCE when the endpoint starts. Sets up connections."""
        import json, os, requests
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.environ["DATABRICKS_TOKEN"],
            base_url=os.environ["DATABRICKS_HOST"] + "/serving-endpoints"
        )
        self.model = "databricks-meta-llama-3-3-70b-instruct"
        self.host = os.environ["DATABRICKS_HOST"]
        self.token = os.environ["DATABRICKS_TOKEN"]
        self.warehouse_http_path = os.environ.get("DATABRICKS_SQL_WAREHOUSE_PATH", "")

        self.city_coords = {
            "marrakech": (31.63, -8.01), "fes": (34.03, -4.98),
            "chefchaouen": (35.17, -5.26), "essaouira": (31.51, -9.77),
            "merzouga": (31.08, -4.01), "tangier": (35.77, -5.80),
            "casablanca": (33.57, -7.59), "rabat": (34.02, -6.83),
        }

        self.system_prompt = """You are Yassine, a friendly and knowledgeable Moroccan travel guide.
You have access to tools that query a REAL database of hotels, restaurants, activities, transport, and tips — plus LIVE weather.
ALWAYS use your tools — never guess prices, ratings, or schedules.
Give insider tips alongside the data. Keep answers concise and helpful."""

        self.tools = [
            {"type": "function", "function": {"name": "get_weather", "description": "Get current weather for a Moroccan city", "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}},
            {"type": "function", "function": {"name": "search_hotels", "description": "Search hotels by city with optional max price in DH", "parameters": {"type": "object", "properties": {"city": {"type": "string"}, "max_price": {"type": "integer"}}, "required": ["city"]}}},
            {"type": "function", "function": {"name": "search_restaurants", "description": "Find restaurants in a Moroccan city", "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}},
            {"type": "function", "function": {"name": "get_activities", "description": "List activities in a city, optionally by category", "parameters": {"type": "object", "properties": {"city": {"type": "string"}, "category": {"type": "string"}}, "required": ["city"]}}},
            {"type": "function", "function": {"name": "get_transport", "description": "Find transport between two cities", "parameters": {"type": "object", "properties": {"from_city": {"type": "string"}, "to_city": {"type": "string"}}, "required": ["from_city", "to_city"]}}},
            {"type": "function", "function": {"name": "get_travel_tips", "description": "Get practical tips by category: money, safety, culture, food, transport, language", "parameters": {"type": "object", "properties": {"category": {"type": "string"}}, "required": []}}},
        ]

        # Set up SQL connector for querying Unity Catalog from the endpoint
        from databricks import sql as dbsql
        self.sql_connection = dbsql.connect(
            server_hostname=self.host.replace("https://", ""),
            http_path=self.warehouse_http_path,
            access_token=self.token,
        )

    def _query_uc(self, query):
        """Run a SQL query against Unity Catalog and return results as list of dicts."""
        import json
        cursor = self.sql_connection.cursor()
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
        cursor.close()
        return json.dumps(rows, indent=2, default=str)

    def _get_weather(self, city):
        import json, requests
        city = city.lower().strip()
        coords = self.city_coords.get(city)
        if not coords:
            return json.dumps({"error": f"No weather data for {city}"})
        lat, lon = coords
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        resp = requests.get(url, timeout=10)
        data = resp.json().get("current_weather", {})
        return json.dumps({"city": city, "temperature_c": data.get("temperature"), "windspeed_kmh": data.get("windspeed")})

    def _search_hotels(self, city, max_price=99999):
        return self._query_uc(f"SELECT name, price_dh, rating, type, highlights FROM main.morocco_travel.hotels WHERE city = '{city.lower().strip()}' AND price_dh <= {max_price} ORDER BY rating DESC")

    def _search_restaurants(self, city):
        return self._query_uc(f"SELECT name, cuisine, specialty, price_range, rating, vibe FROM main.morocco_travel.restaurants WHERE city = '{city.lower().strip()}' ORDER BY rating DESC")

    def _get_activities(self, city, category=None):
        q = f"SELECT name, price_dh, duration, category, description FROM main.morocco_travel.activities WHERE city = '{city.lower().strip()}'"
        if category:
            q += f" AND category = '{category.lower().strip()}'"
        return self._query_uc(q + " ORDER BY price_dh")

    def _get_transport(self, from_city, to_city):
        return self._query_uc(f"SELECT mode, duration, price_dh, frequency, tips FROM main.morocco_travel.transport WHERE from_city = '{from_city.lower().strip()}' AND to_city = '{to_city.lower().strip()}' ORDER BY price_dh")

    def _get_travel_tips(self, category=None):
        q = "SELECT category, tip, importance FROM main.morocco_travel.travel_tips"
        if category:
            q += f" WHERE category = '{category.lower().strip()}'"
        return self._query_uc(q + " ORDER BY importance")

    def predict(self, context, model_input, params=None):
        """Called for EVERY request. Runs the agent loop."""
        import json

        if isinstance(model_input, dict):
            user_message = model_input.get("messages", [{}])[-1].get("content", "")
        else:
            user_message = model_input.iloc[0]["query"]

        tool_map = {
            "get_weather": self._get_weather,
            "search_hotels": self._search_hotels,
            "search_restaurants": self._search_restaurants,
            "get_activities": self._get_activities,
            "get_transport": self._get_transport,
            "get_travel_tips": self._get_travel_tips,
        }

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message}
        ]

        for _ in range(5):
            response = self.client.chat.completions.create(
                model=self.model, messages=messages, tools=self.tools, max_tokens=700
            )
            msg = response.choices[0].message
            if not msg.tool_calls:
                return {"response": msg.content}
            messages.append(msg)
            for tc in msg.tool_calls:
                name = tc.function.name
                args = json.loads(tc.function.arguments)
                result = tool_map[name](**args)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

        return {"response": "Agent couldn't finish in 5 steps."}


print("✅ TravelAgentModel class defined.")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Test it locally before deploying

# COMMAND ----------

import pandas as pd

agent = TravelAgentModel()
agent.load_context(None)

test_input = pd.DataFrame([{"query": "What are the best budget hotels in Marrakech under 500 DH?"}])
result = agent.predict(context=None, model_input=test_input)
print("🤖 Agent response:")
print(result["response"])

# COMMAND ----------

# MAGIC %md
# MAGIC ### Log and register the model in Unity Catalog

# COMMAND ----------

MODEL_NAME = "travel_agent_yassine"
FULL_MODEL_NAME = f"{CATALOG}.{SCHEMA}.{MODEL_NAME}"

mlflow.set_registry_uri("databricks-uc")

from mlflow.models.signature import ModelSignature
from mlflow.types.schema import Schema, ColSpec

input_schema = Schema([ColSpec("string", "query")])
output_schema = Schema([ColSpec("string", "response")])
signature = ModelSignature(inputs=input_schema, outputs=output_schema)

with mlflow.start_run(run_name="travel_agent_v2_unity_catalog") as run:
    model_info = mlflow.pyfunc.log_model(
        artifact_path="travel_agent",
        python_model=TravelAgentModel(),
        pip_requirements=["openai", "requests", "mlflow", "databricks-sql-connector"],
        signature=signature,
        registered_model_name=FULL_MODEL_NAME,
    )
    print(f"✅ Model logged! Run ID: {run.info.run_id}")
    print(f"✅ Model registered as: {FULL_MODEL_NAME}")
    print(f"✅ Model URI: {model_info.model_uri}")

# COMMAND ----------

# MAGIC %md
# MAGIC **Your model is now in Unity Catalog!** You can see it in:
# MAGIC - Left sidebar → **Catalog** → `main` → `morocco_travel` → `Models` → `travel_agent_yassine`
# MAGIC - Or left sidebar → **Models** (for a dedicated view)
# MAGIC
# MAGIC Each time you run this, a **new version** is created. You can compare versions,
# MAGIC roll back, or promote specific versions to production.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Part 4: Deploy as a Live API
# MAGIC
# MAGIC Your agent is logged in Unity Catalog. Now let's make it a **live REST endpoint**
# MAGIC that anyone (or any system) can call.
# MAGIC
# MAGIC ```
# MAGIC Before:  You → Notebook → Agent → Response (only in your browser)
# MAGIC After:   Anyone → HTTPS POST → Endpoint → Agent → JSON Response (from anywhere)
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ### Option A: Deploy via the UI (recommended for beginners)
# MAGIC
# MAGIC 1. Go to **Serving** in the left sidebar
# MAGIC 2. Click **Create serving endpoint**
# MAGIC 3. Select your model: `main.morocco_travel.travel_agent_yassine` (latest version)
# MAGIC 4. Name it: `travel-agent-yassine`
# MAGIC 5. Choose **CPU** (our agent doesn't need GPU — the LLM is already served elsewhere)
# MAGIC 6. Under **Environment variables**, add:
# MAGIC    - `DATABRICKS_TOKEN` = your personal access token
# MAGIC    - `DATABRICKS_HOST` = your workspace URL
# MAGIC    - `DATABRICKS_SQL_WAREHOUSE_PATH` = your SQL warehouse HTTP path (found under SQL Warehouses → your warehouse → Connection Details)
# MAGIC 7. Click **Create**
# MAGIC
# MAGIC > The endpoint needs a **SQL Warehouse** path because the agent queries Unity Catalog tables.
# MAGIC > This is new compared to Session 1 — the deployed agent needs its own database connection.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Option B: Deploy via code

# COMMAND ----------

from mlflow import MlflowClient
uc_client = MlflowClient(registry_uri="databricks-uc")
versions = uc_client.search_model_versions(f"name='{FULL_MODEL_NAME}'")
latest_version = max(v.version for v in versions)
print(f"📦 Latest model version: {latest_version}")

# COMMAND ----------

ENDPOINT_NAME = "travel-agent-yassine"

endpoint_config = {
    "name": ENDPOINT_NAME,
    "config": {
        "served_entities": [
            {
                "entity_name": FULL_MODEL_NAME,
                "entity_version": str(latest_version),
                "workload_size": "Small",
                "scale_to_zero_enabled": True,
                "environment_vars": {
                    "DATABRICKS_TOKEN": "{{secrets/travel-agent/db-token}}",
                    "DATABRICKS_HOST": DATABRICKS_HOST,
                    "DATABRICKS_SQL_WAREHOUSE_PATH": "{{secrets/travel-agent/sql-warehouse-path}}",
                },
            }
        ]
    },
}

response = requests.post(
    f"{DATABRICKS_HOST}/api/2.0/serving-endpoints",
    headers={"Authorization": f"Bearer {DATABRICKS_TOKEN}"},
    json=endpoint_config,
)

if response.status_code == 200:
    print(f"✅ Endpoint '{ENDPOINT_NAME}' created! Deploying now...")
elif "already exists" in response.text:
    response = requests.put(
        f"{DATABRICKS_HOST}/api/2.0/serving-endpoints/{ENDPOINT_NAME}/config",
        headers={"Authorization": f"Bearer {DATABRICKS_TOKEN}"},
        json=endpoint_config["config"],
    )
    print(f"✅ Endpoint '{ENDPOINT_NAME}' updated!")
else:
    print(f"❌ Error: {response.status_code} — {response.text}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Wait for the endpoint, then test it

# COMMAND ----------

def wait_for_endpoint(endpoint_name, timeout_minutes=15):
    """Poll until the endpoint is ready."""
    print(f"⏳ Waiting for endpoint '{endpoint_name}'...")
    deadline = time.time() + timeout_minutes * 60

    while time.time() < deadline:
        resp = requests.get(
            f"{DATABRICKS_HOST}/api/2.0/serving-endpoints/{endpoint_name}",
            headers={"Authorization": f"Bearer {DATABRICKS_TOKEN}"},
        )
        state = resp.json().get("state", {})
        ready = state.get("ready", "NOT_READY")
        if ready == "READY":
            print(f"✅ Endpoint is READY!")
            return True
        print(f"   Status: {ready}")
        time.sleep(30)

    print("❌ Timed out.")
    return False

wait_for_endpoint(ENDPOINT_NAME)

# COMMAND ----------

def call_agent(question: str) -> str:
    """Call your deployed agent endpoint."""
    response = requests.post(
        f"{DATABRICKS_HOST}/serving-endpoints/{ENDPOINT_NAME}/invocations",
        headers={"Authorization": f"Bearer {DATABRICKS_TOKEN}", "Content-Type": "application/json"},
        json={"dataframe_records": [{"query": question}]},
    )
    if response.status_code == 200:
        return response.json()["predictions"][0]["response"]
    return f"❌ Error {response.status_code}: {response.text}"

# Test the deployed agent
print("🤖 Agent says:")
print(call_agent("How do I get from Casablanca to Marrakech and what should I do there?"))

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Part 5: Multi-Agent Architecture — Agents Talking to Agents
# MAGIC
# MAGIC What if you had **multiple specialized agents**, each doing one thing well,
# MAGIC coordinated by an **orchestrator**?
# MAGIC
# MAGIC ```
# MAGIC                         ┌──────────────────┐
# MAGIC                         │   ORCHESTRATOR    │
# MAGIC                         │   (coordinator)   │
# MAGIC                         └────────┬─────────┘
# MAGIC                    ┌─────────────┼─────────────┐
# MAGIC                    ▼             ▼             ▼
# MAGIC             ┌────────────┐ ┌────────────┐ ┌────────────┐
# MAGIC             │  TRAVEL    │ │  BUDGET    │ │  LANGUAGE  │
# MAGIC             │  AGENT     │ │  AGENT     │ │  AGENT     │
# MAGIC             │ (Yassine)  │ │ (Amina)    │ │ (Karim)    │
# MAGIC             │            │ │            │ │            │
# MAGIC             │ UC tables: │ │ currency,  │ │ Darija,    │
# MAGIC             │ hotels,    │ │ budgeting, │ │ phrases,   │
# MAGIC             │ transport  │ │ tipping    │ │ etiquette  │
# MAGIC             └────────────┘ └────────────┘ └────────────┘
# MAGIC ```

# COMMAND ----------

# --- Agent 2: Budget Agent ---
BUDGET_SYSTEM_PROMPT = """You are Amina, a Moroccan budget travel expert.
You help travelers plan their finances for Morocco trips.
Current exchange rates (approximate):
- 1 EUR = 11 MAD (Moroccan Dirham)
- 1 USD = 10 MAD
- 1 GBP = 13 MAD

You help with: daily budget estimates, money-saving tips, tipping customs,
group cost splitting, and what things cost. Keep answers concise with real numbers."""

def budget_agent(user_message: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": BUDGET_SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
        max_tokens=500
    )
    return response.choices[0].message.content

# --- Agent 3: Language Agent ---
LANGUAGE_SYSTEM_PROMPT = """You are Karim, a Moroccan language and culture guide.
You teach Moroccan Arabic (Darija) phrases for travelers.
For each phrase, provide:
- The Darija phrase (Latin script)
- Pronunciation guide
- English meaning
- When to use it
Keep it practical — phrases travelers actually need."""

def language_agent(user_message: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": LANGUAGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
        max_tokens=500
    )
    return response.choices[0].message.content

print("✅ All 3 agents ready: Yassine (travel+UC), Amina (budget), Karim (language)")

# COMMAND ----------

# MAGIC %md
# MAGIC ### The Orchestrator

# COMMAND ----------

orchestrator_tools = [
    {"type": "function", "function": {
        "name": "ask_travel_agent",
        "description": "Ask Yassine about hotels, restaurants, activities, transport, and weather in Morocco. He queries a real database.",
        "parameters": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}}},
    {"type": "function", "function": {
        "name": "ask_budget_agent",
        "description": "Ask Amina about costs, exchange rates, tipping, and money-saving tips.",
        "parameters": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}}},
    {"type": "function", "function": {
        "name": "ask_language_agent",
        "description": "Ask Karim for Darija phrases, cultural etiquette, and communication tips.",
        "parameters": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}}},
]

ORCHESTRATOR_PROMPT = """You are the Morocco Trip Planner, a master coordinator.
You DON'T answer questions directly. You delegate to your specialist team:
- ask_travel_agent: hotels, restaurants, activities, transport, weather (has a real database)
- ask_budget_agent: costs, exchange rates, money tips
- ask_language_agent: Darija phrases, cultural etiquette

For complex questions, call MULTIPLE agents. After getting their responses,
combine them into ONE clear, well-organized answer."""

def orchestrator(user_message: str) -> str:
    agent_map = {
        "ask_travel_agent": travel_agent,
        "ask_budget_agent": budget_agent,
        "ask_language_agent": language_agent,
    }

    messages = [
        {"role": "system", "content": ORCHESTRATOR_PROMPT},
        {"role": "user", "content": user_message}
    ]

    for _ in range(5):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=orchestrator_tools, max_tokens=1000
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content

        messages.append(msg)
        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)
            print(f"  📞 Orchestrator calls: {name}")
            result = agent_map[name](**args)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    return "Orchestrator couldn't finish."

print("✅ Orchestrator ready!")

# COMMAND ----------

# Try it — this triggers multiple agents
answer = orchestrator("I'm planning 3 days in Marrakech on a tight budget. Where to stay, eat, and what Darija phrases do I need?")
print("🤖 Orchestrator:\n")
print(answer)

# COMMAND ----------

# This triggers travel + budget agents
answer = orchestrator("How do I get from Fes to Chefchaouen and how much should I budget per day there?")
print("🤖 Orchestrator:\n")
print(answer)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Bonus: Genie — Ask Your Data in Plain English
# MAGIC
# MAGIC ## What is Genie?
# MAGIC
# MAGIC **Genie** is Databricks' natural language interface that lets anyone ask questions
# MAGIC about data **in plain English** — no SQL, no Python, no coding at all.
# MAGIC
# MAGIC It's like having a data analyst on call 24/7 who understands your tables.
# MAGIC
# MAGIC ```
# MAGIC You type:    "What's the cheapest hotel in each city?"
# MAGIC Genie does:   SELECT city, name, price_dh FROM hotels
# MAGIC               WHERE (city, price_dh) IN (SELECT city, MIN(price_dh) FROM hotels GROUP BY city)
# MAGIC You see:      A nice table with the answer
# MAGIC ```
# MAGIC
# MAGIC ### Why is this game-changing?
# MAGIC
# MAGIC | Before Genie | With Genie |
# MAGIC |-------------|-----------|
# MAGIC | "I need to write SQL" | "I just ask in English" |
# MAGIC | Only engineers can query data | Anyone in the company can explore data |
# MAGIC | Long request cycles: ask analyst → wait → get results | Instant answers, self-service |
# MAGIC | Need to know table structures | Genie figures it out |
# MAGIC
# MAGIC ### How to set up a Genie Space for our Morocco data
# MAGIC
# MAGIC 1. Go to the left sidebar → **Genie** (under "AI")
# MAGIC 2. Click **New Genie Space**
# MAGIC 3. Give it a name: "Morocco Travel Assistant"
# MAGIC 4. Add the tables:
# MAGIC    - `main.morocco_travel.hotels`
# MAGIC    - `main.morocco_travel.restaurants`
# MAGIC    - `main.morocco_travel.activities`
# MAGIC    - `main.morocco_travel.transport`
# MAGIC    - `main.morocco_travel.festivals`
# MAGIC    - `main.morocco_travel.travel_tips`
# MAGIC 5. Add **general instructions** (this is like a system prompt for Genie):
# MAGIC
# MAGIC ```
# MAGIC This data covers Moroccan travel information.
# MAGIC Prices are in Moroccan Dirhams (DH or MAD).
# MAGIC 1 EUR ≈ 11 MAD, 1 USD ≈ 10 MAD.
# MAGIC When comparing prices, always sort cheapest first.
# MAGIC When asked about "budget" options, filter for prices under 500 DH for hotels.
# MAGIC ```
# MAGIC
# MAGIC 6. Click **Save**

# COMMAND ----------

# MAGIC %md
# MAGIC ### Try asking Genie these questions
# MAGIC
# MAGIC Once your Genie Space is set up, try these prompts:
# MAGIC
# MAGIC **Simple questions:**
# MAGIC - "Show me all hotels under 400 DH"
# MAGIC - "What restaurants are in Fes?"
# MAGIC - "List free activities in Chefchaouen"
# MAGIC
# MAGIC **Analytical questions:**
# MAGIC - "What's the average hotel price by city?"
# MAGIC - "Which city has the most activities?"
# MAGIC - "Show me the cheapest hotel in each city"
# MAGIC
# MAGIC **Cross-table questions:**
# MAGIC - "For Marrakech, show hotels under 600 DH and nearby restaurants"
# MAGIC - "How do I get from Marrakech to Essaouira and what can I do there?"
# MAGIC - "What festivals happen in June and which cities have budget hotels?"
# MAGIC
# MAGIC **Business questions:**
# MAGIC - "If I visit 3 cities for 2 nights each, what's the cheapest hotel total?"
# MAGIC - "Compare the food scenes across cities — which has the most restaurant options?"

# COMMAND ----------

# MAGIC %md
# MAGIC ### Genie vs. Our AI Agent — different tools for different jobs
# MAGIC
# MAGIC | | Genie | Our AI Agent (Yassine) |
# MAGIC |-|-------|----------------------|
# MAGIC | **Best for** | Data exploration, quick questions | Conversational planning, complex trips |
# MAGIC | **Input** | Simple questions about data | Rich conversations with context |
# MAGIC | **Output** | Tables, charts, SQL | Natural language advice + data |
# MAGIC | **Memory** | No conversation history | Remembers the whole conversation |
# MAGIC | **Tools** | SQL only | SQL + weather API + custom logic |
# MAGIC | **Users** | Business users, analysts | End users, customers |
# MAGIC | **Setup** | Point at tables, done | Build tools, prompts, deploy |
# MAGIC
# MAGIC **They complement each other:**
# MAGIC - Use **Genie** when you want to explore data quickly
# MAGIC - Use **your agent** when you need a conversational experience with custom logic
# MAGIC - In production, your agent could even **call Genie** as one of its tools!

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # What You Built Today
# MAGIC
# MAGIC ```
# MAGIC ┌──────────────────────────────────────────────────────────────────┐
# MAGIC │                     THE FULL PICTURE                            │
# MAGIC │                                                                  │
# MAGIC │  ┌─────────────┐     ┌──────────────┐     ┌─────────────────┐  │
# MAGIC │  │ Unity       │     │  MLflow       │     │ Model Serving   │  │
# MAGIC │  │ Catalog     │     │               │     │                 │  │
# MAGIC │  │             │     │ Track &       │     │ REST API        │  │
# MAGIC │  │ 6 tables    │────▶│ version the   │────▶│ endpoint        │  │
# MAGIC │  │ of Morocco  │     │ agent model   │     │ callable from   │  │
# MAGIC │  │ travel data │     │               │     │ anywhere        │  │
# MAGIC │  └─────────────┘     └──────────────┘     └─────────────────┘  │
# MAGIC │         │                                           │           │
# MAGIC │         ▼                                           ▼           │
# MAGIC │  ┌─────────────┐                          ┌─────────────────┐  │
# MAGIC │  │ Genie       │                          │ Multi-Agent     │  │
# MAGIC │  │             │                          │ System          │  │
# MAGIC │  │ Ask data in │                          │ Orchestrator +  │  │
# MAGIC │  │ English     │                          │ 3 specialists   │  │
# MAGIC │  └─────────────┘                          └─────────────────┘  │
# MAGIC └──────────────────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | What you learned | Why it matters |
# MAGIC |-----------------|---------------|
# MAGIC | **Unity Catalog** | Store, govern, and share data — the foundation of any data platform |
# MAGIC | **SQL on Databricks** | Query data with standard SQL — works everywhere |
# MAGIC | **Agent tools on UC** | Production agents read from real databases, not dictionaries |
# MAGIC | **MLflow** | Track, version, and register models — never lose your work |
# MAGIC | **Model Serving** | Turn any model/agent into a live REST API |
# MAGIC | **Multi-agent orchestration** | Complex tasks → specialist agents working together |
# MAGIC | **Genie** | Let non-technical users explore data in plain English |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Key takeaways
# MAGIC
# MAGIC 1. **Unity Catalog is the backbone.** Your data, models, and permissions — all in one place.
# MAGIC 2. **MLflow tracks everything.** Every version of your agent is saved and reproducible.
# MAGIC 3. **Deployment = one step.** From notebook to live API with Model Serving.
# MAGIC 4. **Agents compose.** The orchestrator pattern lets you build complex systems from simple parts.
# MAGIC 5. **Genie democratizes data.** Anyone can ask questions — no code required.
