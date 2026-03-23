# Build Your First AI Agent on Databricks

A hands-on workshop where you go from a simple LLM call to a fully working AI agent — step by step.

**No AI experience required.** If you can click "Run", you can do this.

---

## What you'll build

A travel assistant for Morocco that:
- Checks **live weather** from a real API
- Looks up **real hotel prices and ratings**
- Recommends **restaurants and activities**
- **Remembers** your conversation
- And gets **evaluated** to measure quality

You'll build it in 6 progressive steps — each one adds a new capability.

---

## Before the workshop (5 min setup)

### Step 1: Create a Databricks account

1. Go to **[databricks.com/try-databricks](https://www.databricks.com/try-databricks)**
2. Click **Start Free Trial**
3. Pick a cloud provider (AWS or Azure — either works)
4. Wait ~2 minutes for your workspace to be created
5. Log in and verify you see the home page

> Use the **Free Trial**, not Community Edition. We need access to AI models and serverless compute.

### Step 2: Import the workshop notebook

Once you're logged into Databricks:

1. In the left sidebar, click **Workspace**
2. Next to your username folder, click the **...** menu then **Import**
3. Select **URL** and paste this link:

   ```
   https://raw.githubusercontent.com/Fatiine/ai-agent-workshop/main/01_session.py
   ```

4. Click **Import**. The notebook appears in your workspace.

### Step 3: Connect to compute

1. Open the imported notebook (`01_session`)
2. In the top-right corner, click **Connect**
3. Select **Serverless**
4. Wait for the green dot to appear — you're connected!

> If Serverless is not available, click **Create new resource** and select the smallest cluster option.

### Step 4: Verify everything works

Run the first two code cells (click the cell, then press **Shift+Enter**):

- Cell 1 installs a Python library (~15 seconds)
- Cell 2 connects to the AI model

If you see **"Connected! Ready to go."** — you're all set for the workshop!

---

## What happens during the workshop

| Step | What you learn | Time |
|------|---------------|------|
| 1 | **Talk to an LLM** — send a message, get a response | 5 min |
| 2 | **System prompts** — give the AI a personality and rules | 10 min |
| 3 | **Tools** — give the AI access to real data (live weather API, hotels, restaurants) | 20 min |
| 4 | **Memory** — make the AI remember the conversation | 15 min |
| 5 | **Compare** — see all 4 versions side by side | 10 min |
| 6 | **Evaluate** — test if the agent is good with automated checks | 10 min |

Everything runs in your browser. No local installation needed.

---

## Troubleshooting

<details>
<summary><strong>I can't find the Import button</strong></summary>

Make sure you're in the **Workspace** section (left sidebar). Right-click on your username folder or use the **...** menu next to it. The Import option should appear.
</details>

<details>
<summary><strong>"Model not found" error when running cells</strong></summary>

The default model is `databricks-meta-llama-3-3-70b-instruct`. If it's not available on your workspace, try changing the `MODEL` variable in the notebook to:
```python
MODEL = "databricks-dbrx-instruct"
```
or
```python
MODEL = "databricks-mixtral-8x7b-instruct"
```
</details>

<details>
<summary><strong>Cells are running slowly</strong></summary>

The first call to the model is always slow (~10-30 seconds) because the model needs to "warm up". Subsequent calls are much faster. This is normal.
</details>

<details>
<summary><strong>I get a "kernel restarting" message after the first cell</strong></summary>

That's expected! The first cell installs a library and restarts the Python environment. Just move to the next cell and continue.
</details>

<details>
<summary><strong>I can't connect to Serverless compute</strong></summary>

Click **Connect** → **More options** → **Create new resource**. Select the smallest available cluster type. It takes ~2 minutes to start.
</details>

---

## Questions?

Raise your hand during the workshop, or open an issue in this repo.

See you there! 🚀
