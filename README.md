# Predictive maintenance on Databricks

Predict which pumps will fail in the next 7 days, from hourly sensor data. The project covers the
whole path, from raw files to a ranked inspection list, and is built to be learned from one phase at a time.

```mermaid
flowchart LR
    A[Raw files] --> B[(Bronze<br>as received)] --> C[(Silver<br>cleaned)] --> D[(Gold<br>features + label)]
    D --> E[Train with MLflow] --> F[Champion model]
    D --> G[Score today's pumps]
    F --> G --> H[(Predictions)]
```

## The phases

Do them in order. Each folder holds one notebook and a `LESSON.md` with the idea, what to look for in
the code, exercises and an interview question. The folders are added one phase at a time.

| Phase | You build | You learn |
|---|---|---|
| 1. Setup | Schema, volume and raw sensor files | Unity Catalog, notebook parameters |
| 2. Bronze | Raw tables | Auto Loader, checkpoints |
| 3. Silver | Clean tables, in SQL | Deduplication, rejects, data checks |
| 4. Gold | One row per pump per day | Window functions, labels, leakage |
| 5. Train | A registered model | Time splits, MLflow, alert cost |
| 6. Score | Daily predictions and a scheduled job | MERGE, model aliases, bundles |

## Run it on Databricks

1. Sign up for [Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition).
   It has daily usage limits and is for
   [non-commercial use only](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
2. In the workspace, choose **Create > Git folder** and paste this repository's URL.
3. Open `phase_1_setup/01_setup_and_generate`, connect to **Serverless**, and choose **Run all**.
4. Continue with phase 2, and so on.

If `from pdm.config import Config` fails, the notebook did not start in its own folder. Replace
`os.path.abspath("..")` with the full path of this project, such as `/Workspace/Users/<you>/<repo>`.

## Run it on your laptop

This needs Python 3.11 or newer and Java 17 or 21.

```bash
pip install -r local/requirements.txt
python local/run_local.py        # all phases
python local/run_local.py 4 5    # only phases 4 and 5
pytest                           # the tests
```

The runner executes the same notebooks and replaces the three parts that exist only on Databricks:
Auto Loader, volumes and the Unity Catalog model registry.

## Results

From a local run, on the last 46 days of labelled data, which played no part in training or tuning:

| | Failures caught | False alerts | Cost |
|---|---|---|---|
| No alerts at all | 0 of 77 | 0 | $770,000 |
| Simple vibration rule | 45 of 77 | 110 | $397,500 |
| Gradient boosting | 62 of 77 | 96 | $229,000 |

**The data is simulated and the prices are invented** ($10,000 per missed failure, $500 per inspection).
The numbers show that the method works. They are not evidence about real pumps.

## Shared code

`pdm/` holds the code that several phases use: `config.py` (names), `simulate.py` (the fake fleet)
and, from phase 5, `modeling.py` (splitting, feature list and alert cost).
